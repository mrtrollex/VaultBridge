"""Managed workspace revisions stored in the account database."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.config import Settings
from app.core.storage_identity import (
    StorageUnavailableError,
    directory_writable,
    load_confirmations,
    ordinary_directory,
    upgrade_confirmations,
    verify_directory,
)
from app.services.account_state import AccountError, AccountStore, _matches, authenticated_required, unavailable
from app.services.knowledge_spaces import (
    DEFAULT_SPACE_ID,
    SpaceError,
    SpaceRegistry,
    _label,
    _native_path,
    parse_knowledge_spaces,
    validate_space_id,
)

FEATURES = {
    "automatic_indexing": None,
    "semantic_watch_enabled": "SEMANTIC_WATCH_ENABLED",
    "mcp_http_enabled": "MCP_HTTP_ENABLED",
    "mcp_write_enabled": "MCP_WRITE_ENABLED",
    "dashboard_quick_capture_enabled": "DASHBOARD_QUICK_CAPTURE_ENABLED",
}
INDEX_OPTIONS = (
    "semantic_model", "semantic_chunk_chars", "semantic_chunk_overlap", "semantic_embed_batch_size",
    "semantic_onnx_cpu_mem_arena", "semantic_index_batch_size", "semantic_watch_debounce_seconds",
)
WRITE_OPERATIONS = {"create_note", "append_note", "update_note_section", "capture"}
TOOL_OPERATIONS = {
    "read_note": "read_note", "read_notes": "read_note", "list_notes": "list_notes",
    "search_notes": "literal_search", "related_notes": "semantic_retrieval",
    "duplicate_candidates": "duplicate_candidates", "note_links": "relationships",
    "note_backlinks": "relationships", "knowledge_query": "knowledge_query",
    "knowledge_hygiene_scan": "hygiene", "create_note": "create_note", "append_note": "append_note",
    "capture_note": "capture", "update_note_section": "update_note_section",
}
RELEASE_ADDITIONS = {"capture_note", "update_note_section", "read_notes"}
V160_APPROVAL = "V160_STORAGE_IDENTITY_JSON"
V160_MOUNTS = (Path("/vault"), Path("/data"))
HOST_FIELDS = {
    "API_KEY", "API_KEY_PREVIOUS", "STORAGE_IDENTITY_FILE", "APP_STATE_PATH", "APP_STATE_GUARD_PATH",
    "ACCOUNT_HTTPS_ORIGIN", "MAX_NOTE_BYTES", "RATE_LIMIT_ENABLED", "RATE_LIMIT_REQUESTS",
    "RATE_LIMIT_WINDOW_SECONDS", "RATE_LIMIT_MAX_CLIENTS",
}


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    number: int
    implicit: bool
    spaces: list[dict] = Field(max_length=8)
    features: dict[str, bool]
    index_options: dict
    hosts: list[str] = Field(max_length=32)
    origins: list[str] = Field(max_length=32)
    mounts: list[str] = Field(max_length=16)
    receipts: dict[str, dict]
    unprovisioned: list[str] = Field(default_factory=list)
    permissions: dict[str, dict[str, list[str]]]
    grant_bindings: dict[str, str] = Field(default_factory=dict)
    tools: list[str]
    external_keys: bool
    verifier: str | None = None
    inherited_http: bool = False

    def binding(self, space):
        return hashlib.sha256(_json([
            (path, self.receipts.get(path))
            for path in (space["root"], space["semantic_data_path"])
        ]).encode("ascii")).hexdigest()

    def bound_ids(self):
        return {space["space_id"] for space in self.spaces
                if self.grant_bindings.get(space["space_id"]) == self.binding(space)}

    def prune_grants(self):
        bound = self.bound_ids()
        self.grant_bindings = {sid: binding for sid, binding in self.grant_bindings.items() if sid in bound}
        self.permissions = {kind: {sid: grants for sid, grants in scopes.items() if sid in bound}
                            for kind, scopes in self.permissions.items()}
        self.tools = sorted({tool for tools in self.permissions["mcp_tools"].values() for tool in tools})

    def http_rules_approved(self):
        return _exact_rules(self.hosts, self.origins) or (self.inherited_http and self.external_keys)

    def definitions(self):
        return parse_knowledge_spaces(_json({"version": 1, "spaces": self.spaces}), managed=True)

    def settings(self, host):
        definitions = self.definitions()
        default = next((item for item in definitions if item.space_id == DEFAULT_SPACE_ID), None)
        effective = host.model_copy(update={
            **self.index_options,
            **{name: self.features[name] for name, env in FEATURES.items() if env is not None},
            "knowledge_spaces_json": None if self.implicit else "managed",
            "vault_path": default.root_binding if default else host.vault_path,
            "semantic_data_path": default.semantic_data_binding if default else host.semantic_data_path,
            "mcp_http_allowed_hosts": tuple(self.hosts),
            "mcp_http_allowed_origins": tuple(self.origins),
        })
        effective._managed = True
        effective._managed_revision = self.number
        effective._implicit_layout = self.implicit
        effective._managed_storage_receipts = self.receipts
        effective._knowledge_space_definitions = definitions
        effective._automatic_indexing = self.features["automatic_indexing"]
        supported, tools = _permissions(
            self.spaces, http=self.features["mcp_http_enabled"], writes=self.features["mcp_write_enabled"], named=True,
        )
        bound = self.bound_ids()
        effective._machine_permissions = {
            kind: {sid: sorted(set(grants) & set(supported[kind].get(sid, ())))
                   for sid, grants in scopes.items() if sid in supported[kind] and sid in bound}
            for kind, scopes in self.permissions.items()
        }
        effective._machine_tools = frozenset(
            tool for grants in effective._machine_permissions["mcp_tools"].values() for tool in grants
            if tool in tools and tool in self.tools
        )
        effective._machine_key_verifier = bytes.fromhex(self.verifier) if self.verifier is not None else None
        external = _external_key_configured(host)
        if external != self.external_keys:
            # Operator-managed credentials may rotate, but the installation cannot switch sources.
            raise AccountError("machine_key_source_changed", 409)
        effective = effective.model_copy(update={
            "mcp_http_enabled": effective.mcp_http_enabled and bool(external or self.verifier)
            and self.http_rules_approved(),
        })
        return effective


class ManagedState(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    serial: int = 0
    active: Revision | None = None
    pending: Revision | None = None
    previous: Revision | None = None
    activate: bool = False
    error: str | None = None
    retired: list[str] = Field(default_factory=list)
    decisions: list[dict] = Field(default_factory=list)
    baseline: str | None = None


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _preview_token(revision):
    return hashlib.sha256(_json(revision.model_dump()).encode("ascii")).hexdigest()


def _external_key_configured(settings):
    current = bool(settings.api_key.get_secret_value())
    if not current and settings.previous_api_key.get_secret_value():
        raise AccountError("invalid_machine_key_source", 422)
    return current


def _exact_rules(hosts, origins):
    from app.core.browser_requests import _origin

    if not hosts or not origins or len(set(hosts)) != len(hosts) or len(set(origins)) != len(origins):
        return False
    host_pattern = r"(?:[a-z0-9][a-z0-9.-]*|\[[0-9a-f:]+\])(?::[0-9]{1,5})?"
    try:
        for host in hosts:
            if not re.fullmatch(host_pattern, host):
                return False
            _origin("https://" + host)
        for origin in origins:
            scheme, host, port = _origin(origin)
            authority = f"[{host}]" if ":" in host else host
            base = f"{scheme}://{authority}"
            if origin not in (base, f"{base}:{port}") or not re.fullmatch(host_pattern, authority):
                return False
    except ValueError:
        return False
    return True


def _serialize(definition):
    policy = definition.policy
    result = {
        "space_id": definition.space_id.value, "root": str(definition.root_binding.absolute()),
        "semantic_data_path": str(definition.semantic_data_binding.absolute()),
        "read": policy.read, "write": policy.write, "indexing": policy.indexing,
        "dialects": sorted(policy.dialects), "capabilities": sorted(policy.capabilities),
    }
    if definition.label is not None:
        result["label"] = definition.label
    return result


def _writable(path):
    return directory_writable(path)


def _permissions(spaces, *, http, writes, named, release=False):
    rest, mcp, tools, per_space_tools = {}, {}, set(), {}
    rest_dialects, mcp_dialects = {}, {}
    for space in spaces:
        if space["read"] != "allow":
            continue
        sid = space["space_id"]
        operations = set(space["capabilities"])
        if space["indexing"] != "enabled":
            operations.discard("semantic_retrieval")
        if space["write"] != "allow" or not _writable(_native_path(space["root"])):
            operations -= WRITE_OPERATIONS
        rest[sid] = sorted(operations - {"capture", "promotion", "update_note_section"})
        rest_dialects[sid] = space["dialects"]
        if not http:
            continue
        if not writes:
            operations -= WRITE_OPERATIONS
        if not named:
            operations.discard("capture")
        inventory = {tool for tool, operation in TOOL_OPERATIONS.items() if operation in operations}
        if release:
            inventory -= RELEASE_ADDITIONS
        tools.update(inventory)
        per_space_tools[sid] = sorted(inventory)
        mcp[sid] = sorted({TOOL_OPERATIONS[tool] for tool in inventory})
        mcp_dialects[sid] = space["dialects"]
    return {
        "rest": rest, "mcp": mcp, "mcp_tools": per_space_tools,
        "rest_dialects": rest_dialects, "mcp_dialects": mcp_dialects,
    }, sorted(tools)


def _state(db):
    row = db.execute("SELECT document FROM managed_configuration WHERE id = 1").fetchone()
    if row is None:
        return ManagedState()
    try:
        return ManagedState.model_validate_json(row[0])
    except ValidationError:
        raise unavailable() from None


def _save(store, db, identity, state):
    old_seal = store._configuration_seal(db)
    db.execute(
        "INSERT INTO managed_configuration VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET document = excluded.document",
        (state.model_dump_json(),),
    )
    store._commit_transition(db, identity, old_seal)


def configured(settings):
    return settings.app_state_path is not None or settings.app_state_guard_path is not None


def _check_topology(revision, host, *, require_available):
    settings = revision.settings(host)
    definitions = settings._knowledge_space_definitions
    paths = tuple(path for item in definitions for path in (item.root_binding, item.semantic_data_binding))
    store = AccountStore(settings)
    try:
        store._directories()
    except AccountError:
        raise AccountError("invalid_storage_binding", 422) from None
    available = SpaceRegistry.from_settings(settings, verify_storage=True)._storage_checks
    receipts = load_confirmations(settings.storage_identity_file, (*paths, *store.protected))
    for definition in definitions:
        root, data = definition.root_binding, definition.semantic_data_binding
        if any(str(path) not in revision.mounts for path in (root, data)):
            raise AccountError("mount_not_approved", 422)
        if require_available:
            for path in (root, data):
                receipt = receipts.get(path)
                if receipt != revision.receipts.get(str(path)):
                    raise AccountError("storage_identity_changed", 422)
                if path == data and receipt is None and definition.policy.indexing == "disabled":
                    if str(data) in revision.unprovisioned and _unused_path(data):
                        continue
                verify_directory(path, receipt)
            if definition.space_id not in available:
                raise AccountError("workspace_unavailable", 422)
    return available


def _unused_path(data):
    try:
        data.lstat()
    except FileNotFoundError:
        ancestor = data.parent
        while True:
            try:
                ordinary_directory(ancestor)
            except FileNotFoundError:
                ancestor = ancestor.parent
            else:
                return True
    return False


def _validated(revision, host, *, require_available=True):
    try:
        return _check_topology(revision, host, require_available=require_available)
    except (OSError, SpaceError, StorageUnavailableError, ValueError):
        raise AccountError("invalid_storage_binding", 422) from None


def _expansion(revision):
    proposed, _ = _permissions(
        revision.spaces, http=revision.features["mcp_http_enabled"], writes=revision.features["mcp_write_enabled"],
        named=True,
    )
    choices = []
    for kind, transport in (("rest", "rest"), ("mcp_tools", "mcp")):
        for sid, operations in sorted(proposed[kind].items()):
            current = set(revision.permissions[kind].get(sid, ()))
            for operation in operations:
                capability = TOOL_OPERATIONS[operation] if transport == "mcp" else operation
                new_dialect = capability == "relationships" and not set(
                    proposed[transport + "_dialects"].get(sid, ())
                ) <= set(revision.permissions[transport + "_dialects"].get(sid, ()))
                if operation not in current or new_dialect:
                    choices.append({"transport": transport, "workspace": sid, "operation": operation})
    return choices


class WorkspaceSettings:
    def __init__(self, host):
        self.host = host
        self.store = AccountStore(host)

    def require_generation(self, revision):
        with self.store._transaction() as (db, _):
            state = _state(db)
            if (state.active.number if state.active is not None else None) != revision:
                raise unavailable()
            return state.active, state.serial

    def preview(self, mode, baseline):
        spaces = [_serialize(item) for item in SpaceRegistry.from_settings(
            self.host, verify_storage=True,
        )._definitions]
        fresh = mode == "fresh"
        for space in spaces:
            if fresh and not _writable(_native_path(space["root"])):
                space["write"] = "deny"
            if fresh and self.host.knowledge_spaces_json is None and not _writable(
                _native_path(space["semantic_data_path"])
            ):
                space["indexing"] = "disabled"
        features = {"automatic_indexing": True}
        for name, env in FEATURES.items():
            if env is not None:
                features[name] = getattr(self.host, name)
                if fresh and name not in self.host.model_fields_set:
                    features[name] = True
        mounts = sorted({space[key] for key in ("root", "semantic_data_path") for space in spaces})
        receipts = self.receipts(mounts, {})
        unprovisioned = [space["semantic_data_path"] for space in spaces if space["indexing"] == "disabled"
                         and _unused_path(_native_path(space["semantic_data_path"]))]
        named = self.host.knowledge_spaces_json is not None
        external = _external_key_configured(self.host)
        permissions, tools = _permissions(
            spaces, http=features["mcp_http_enabled"] and (fresh or external),
            writes=features["mcp_write_enabled"], named=named or fresh, release=not fresh and baseline == "v1.6.0",
        )
        revision = Revision(
            number=0, implicit=not named, spaces=spaces, features=features,
            index_options={name: getattr(self.host, name) for name in INDEX_OPTIONS},
            hosts=list(self.host.mcp_http_allowed_hosts), origins=list(self.host.mcp_http_allowed_origins),
            mounts=mounts, receipts=receipts, unprovisioned=unprovisioned,
            permissions=permissions, tools=tools, external_keys=external,
            inherited_http=not fresh and external and self.host.mcp_http_enabled,
        )
        revision.grant_bindings = {space["space_id"]: revision.binding(space) for space in spaces}
        return revision

    def receipts(self, mounts, retained):
        paths = tuple(_native_path(path) for path in mounts)
        operator = load_confirmations(self.host.storage_identity_file, (*paths, *self.store.protected))
        return {str(path): retained.get(str(path), operator.get(path)) for path in paths
                if path in operator or str(path) in retained}

    def view(self, db, state, baseline):
        mode = db.execute("SELECT mode FROM installation WHERE id=1").fetchone()[0]
        baseline = state.baseline or baseline
        preview = self.preview(mode, baseline) if state.active is None and state.pending is None else None
        revision = state.pending or state.active or preview
        if revision is None:
            raise unavailable()
        try:
            available = _validated(revision, self.host, require_available=False)
            validation = {space["space_id"]: ("available" if any(
                sid.value == space["space_id"] for sid in available
            ) else "unavailable") for space in revision.spaces}
        except AccountError as error:
            validation = {"error": error.code}
        return {
            "mode": mode, "serial": state.serial, "queued": state.activate, "error": state.error,
            "baseline": baseline, "baseline_fixed": state.baseline is not None,
            "preview": self.public(preview), "saved": self.public(state.pending), "active": self.public(state.active),
            "preview_token": _preview_token(preview) if preview is not None else None,
            "previous": state.previous is not None, "validation": validation,
            "retired": state.retired, "decisions": state.decisions,
            "expansion": _expansion(revision) if preview is None else [],
            "operator_mounts": sorted(str(path) for path in load_confirmations(self.host.storage_identity_file, ())),
        }

    @staticmethod
    def public(revision):
        if revision is None:
            return None
        return {**revision.model_dump(exclude={"verifier", "receipts", "grant_bindings"}),
                "provisioned": revision.verifier is not None,
                "mcp_rules_approved": revision.http_rules_approved()}

    def execute(self, action, data, digest, *, password=None, generation=None):
        with self.store._transaction() as (db, identity):
            if self.store._session(db, digest, int(self.store.clock())) is None:
                raise authenticated_required()
            account = self.store._account(db)
            if password is not None and not _matches(password, account):
                raise AccountError("invalid_credentials", 401)
            state = _state(db)
            if action == "configuration":
                try:
                    return self.view(db, state, data["baseline"])
                except (SpaceError, OSError, ValueError):
                    raise AccountError("invalid_legacy_configuration", 422) from None
            if type(data.get("serial")) is not int or data["serial"] != state.serial:
                raise AccountError("configuration_changed", 409)
            if action == "preferences":
                active = state.active
                if (active is None or generation != active.number or state.pending is not None
                        or state.activate or state.error is not None):
                    raise AccountError("configuration_changed", 409)
                self.edit_preferences(active, data)
                _validated(active, self.host)
                # Only request-time UI preferences changed. Keep the runtime generation
                # and the last recovery point, but invalidate stale configuration forms.
                state.serial += 1
                _save(self.store, db, identity, state)
                return self.view(db, state, "v1.6.0")
            if action == "discard":
                if state.pending is None:
                    raise AccountError("no_saved_revision", 409)
                state.pending, state.activate, state.error = None, False, None
                state.serial += 1
                _save(self.store, db, identity, state)
                return self.view(db, state, "v1.6.0")
            revision = state.pending or state.active
            if revision is not None:
                revision = revision.model_copy(deep=True)
            key = None
            try:
                if action == "import":
                    if revision is not None:
                        raise AccountError("already_imported", 409)
                    baseline = data["baseline"]
                    if baseline not in ("v1.6.0", "development"):
                        raise AccountError("invalid_upgrade_baseline", 422)
                    if state.baseline is not None and state.baseline != baseline:
                        raise AccountError("invalid_upgrade_baseline", 422)
                    mode = db.execute("SELECT mode FROM installation WHERE id=1").fetchone()[0]
                    revision = self.preview(mode, baseline)
                    if data["mounts"] != revision.mounts or data["preview_token"] != _preview_token(revision):
                        raise AccountError("mount_confirmation_required", 422)
                    state.baseline = baseline
                elif revision is None:
                    raise AccountError("import_required", 409)
                elif action == "save":
                    self.edit(state, revision, data)
                elif action == "permissions":
                    self.decide(state, revision, data, account["username"])
                    if data["decision"] != "expand":
                        state.serial += 1
                        _save(self.store, db, identity, state)
                        return self.view(db, state, "v1.6.0")
                elif action == "provision":
                    if (state.active and state.active.verifier or revision.external_keys
                            or _external_key_configured(self.host)):
                        raise AccountError("machine_key_source_already_set", 409)
                    if db.execute("SELECT mode FROM installation WHERE id=1").fetchone()[0] != "fresh":
                        raise AccountError("fresh_provisioning_only", 409)
                    key = secrets.token_urlsafe(32)
                    revision.verifier = hashlib.sha256(key.encode("ascii")).hexdigest()
                elif action == "activate":
                    if state.pending is None:
                        raise AccountError("no_saved_revision", 409)
                elif action == "recover_configuration":
                    if state.previous is None:
                        raise AccountError("no_previous_revision", 409)
                    revision = state.previous.model_copy(deep=True)
                    revision.spaces = [space for space in revision.spaces if space["space_id"] not in state.retired]
                    revision.mounts = sorted({
                        space[field] for space in revision.spaces for field in ("root", "semantic_data_path")
                    })
                    revision.receipts = {path: receipt for path, receipt in revision.receipts.items()
                                         if path in revision.mounts}
                    revision.unprovisioned = [path for path in revision.unprovisioned if path in revision.mounts]
                    revision.verifier = (state.active or revision).verifier
                    revision.permissions, revision.tools = _intersect_authority(revision, state.active)
                    active = state.active
                    revision.inherited_http = bool(
                        active and active.inherited_http and active.features["mcp_http_enabled"]
                        and (revision.hosts, revision.origins) == (active.hosts, active.origins)
                    )
                    revision.prune_grants()
                else:
                    raise AccountError("invalid_request", 422)
                _validated(revision, self.host)
            except (SpaceError, ValidationError, TypeError, ValueError):
                raise AccountError("invalid_configuration", 422) from None
            state.serial += 1
            if action != "activate":
                revision.number = state.serial
            state.pending = revision
            state.activate = action == "activate"
            state.error = None
            _save(self.store, db, identity, state)
            result = self.view(db, state, "v1.6.0")
            if key is not None:
                result["machine_key"] = key
            return result

    @staticmethod
    def edit_preferences(active, data):
        labels = data["labels"]
        if (type(data["capture"]) is not bool or type(labels) is not dict
                or labels.keys() != {s["space_id"] for s in active.spaces}):
            raise AccountError("invalid_configuration", 422)
        for space in active.spaces:
            name = labels[space["space_id"]]
            if name is None:
                space.pop("label", None)
            else:
                try:
                    space["label"] = _label(name)
                except SpaceError:
                    raise AccountError("invalid_display_name", 422) from None
        active.features["dashboard_quick_capture_enabled"] = data["capture"]

    def edit(self, state, revision, data):
        if type(data["spaces"]) is not list or type(data["features"]) is not dict:
            raise AccountError("invalid_configuration", 422)
        definitions = parse_knowledge_spaces(_json({"version": 1, "spaces": data["spaces"]}), managed=True)
        spaces = [_serialize(item) for item in definitions]
        prior = {item["space_id"]: item for item in revision.spaces}
        active = {item["space_id"]: item for item in state.active.spaces} if state.active else {}
        for space in spaces:
            sid = space["space_id"]
            if sid in state.retired:
                raise AccountError("retired_workspace", 422)
            if (existing := prior.get(sid) or active.get(sid)) is not None:
                if any(space[field] != existing[field] for field in ("root", "semantic_data_path")):
                    raise AccountError("workspace_binding_changed", 422)
            elif sid == "default":
                raise AccountError("default_identity_reserved", 422)
        if (set(data["features"]) != set(FEATURES)
                or any(type(value) is not bool for value in data["features"].values())):
            raise AccountError("invalid_features", 422)
        hosts, origins = data["hosts"], data["origins"]
        if any(type(rules) is not list or len(rules) > 32 or any(
            type(rule) is not str or len(rule) > 255 for rule in rules
        ) for rules in (hosts, origins)):
            raise AccountError("invalid_mcp_rules", 422)
        if ((hosts, origins) != (revision.hosts, revision.origins) and (hosts or origins)
                and not _exact_rules(hosts, origins)):
            raise AccountError("exact_mcp_rules_required", 422)
        if ((hosts, origins) != (revision.hosts, revision.origins)
                or not data["features"]["mcp_http_enabled"]):
            revision.inherited_http = False
        mounts = sorted({space[name] for space in spaces for name in ("root", "semantic_data_path")})
        if mounts != data["mounts"]:
            raise AccountError("mount_confirmation_required", 422)
        revision.spaces = spaces
        revision.features = data["features"]
        revision.hosts, revision.origins = hosts, origins
        revision.mounts = mounts
        revision.unprovisioned = [path for path in revision.unprovisioned if path in mounts]
        retained = {**(state.active.receipts if state.active else {}), **revision.receipts}
        revision.receipts = self.receipts(mounts, retained)
        revision.prune_grants()
        for space in spaces:
            sid = space["space_id"]
            original = prior.get(sid) or active.get(sid)
            if space["write"] == "allow" and (original is None or original["write"] != "allow"):
                path = _native_path(space["root"])
                try:
                    verify_directory(path, revision.receipts.get(str(path)))
                except StorageUnavailableError:
                    raise AccountError("invalid_storage_binding", 422) from None
                if not _writable(path):
                    raise AccountError("workspace_read_only", 422)

    @staticmethod
    def decide(state, revision, data, username):
        decision = data["decision"]
        if decision not in ("retain", "expand", "dismiss"):
            raise AccountError("invalid_permission_decision", 422)
        grants = data["grants"]
        revision.prune_grants()
        current, tools = _permissions(
            revision.spaces, http=revision.features["mcp_http_enabled"], writes=revision.features["mcp_write_enabled"],
            named=True,
        )
        if type(grants) is not list or len(grants) > 128 or bool(grants) != (decision == "expand"):
            raise AccountError("invalid_permission_decision", 422)
        for grant in grants:
            if type(grant) is not dict or set(grant) != {"transport", "workspace", "operation"}:
                raise AccountError("invalid_permission_decision", 422)
            transport, sid, operation = (grant[key] for key in ("transport", "workspace", "operation"))
            validate_space_id(sid)
            if transport == "mcp":
                tool = operation
                operation = TOOL_OPERATIONS.get(tool)
                if tool not in tools:
                    raise AccountError("invalid_permission_decision", 422)
                revision.tools = sorted(set(revision.tools) | {tool})
                previous = revision.permissions["mcp_tools"].setdefault(sid, [])
                revision.permissions["mcp_tools"][sid] = sorted(set(previous) | {tool})
            elif transport != "rest":
                raise AccountError("invalid_permission_decision", 422)
            if operation not in current.get(transport, {}).get(sid, ()):
                raise AccountError("invalid_permission_decision", 422)
            space = next(item for item in revision.spaces if item["space_id"] == sid)
            revision.grant_bindings[sid] = revision.binding(space)
            bucket = revision.permissions[transport].setdefault(sid, [])
            revision.permissions[transport][sid] = sorted(set(bucket) | {operation})
            if operation == "relationships":
                revision.permissions[transport + "_dialects"][sid] = current[transport + "_dialects"][sid]
        if len(state.decisions) >= 128:
            raise AccountError("permission_decision_history_full", 409)
        state.decisions.append({
            "decision": decision, "grants": grants, "administrator": username,
            "time": datetime.now(timezone.utc).isoformat(),
        })


def _intersect_authority(previous, active):
    if active is None:
        return previous.permissions, previous.tools
    bound = {sid for sid in previous.bound_ids() & active.bound_ids()
             if previous.grant_bindings[sid] == active.grant_bindings[sid]}
    return {
        transport: {
            sid: sorted(set(operations) & set(active.permissions[transport].get(sid, ())))
            for sid, operations in spaces.items()
            if sid in bound
        }
        for transport, spaces in previous.permissions.items()
    }, sorted(set(previous.tools) & set(active.tools))


def v160_http_settings(environ):
    """Explicit, environment-only HTTP upgrade. Never open or repair an account store here."""
    if any(key in environ for key in (
        "APP_STATE_PATH", "APP_STATE_GUARD_PATH", "ACCOUNT_HTTPS_ORIGIN", "STORAGE_IDENTITY_FILE",
    )):
        raise unavailable()
    settings = Settings.from_env(environ)
    if (not settings.api_key.get_secret_value().strip()
            or (settings.vault_path, settings.semantic_data_path) != V160_MOUNTS):
        raise unavailable()
    named = settings._knowledge_space_definitions
    if named is not None and (len(named) != 1 or named[0].space_id != DEFAULT_SPACE_ID):
        raise unavailable()
    settings._v160_storage_receipts = upgrade_confirmations(environ[V160_APPROVAL], V160_MOUNTS)
    registry = SpaceRegistry.from_settings(settings, verify_storage=True)
    if DEFAULT_SPACE_ID not in registry._storage_checks:
        raise unavailable()
    permissions, tools = _permissions(
        [_serialize(registry._by_id[DEFAULT_SPACE_ID])], release=True, named=named is not None,
        http=settings.mcp_http_enabled, writes=settings.mcp_write_enabled,
    )
    settings._machine_permissions = permissions
    settings._machine_tools = frozenset(tools)
    return settings


def bootstrap_settings(settings=None, *, maintenance=False, recovery=False):
    """Legacy values are parsed only while they are authoritative."""
    if settings is not None:
        return settings
    if "APP_STATE_PATH" not in os.environ and "APP_STATE_GUARD_PATH" not in os.environ:
        if maintenance and "KNOWLEDGE_SPACES_JSON" in os.environ:
            raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
        return Settings.from_env()
    fields = HOST_FIELDS
    if "VAULTBRIDGE_DATA_LAYOUT" in os.environ:
        # Validate the host layout even when a saved revision owns the workspace definitions.
        fields = fields | {"VAULTBRIDGE_DATA_LAYOUT", "VAULT_PATH", "SEMANTIC_DATA_PATH", V160_APPROVAL}
    host = Settings.from_env({name: os.environ[name] for name in fields if name in os.environ})
    resolved = host

    def check_bindings(db):
        nonlocal resolved
        # A v1 account store has no managed row. Check the real legacy
        # settings before letting the store migrate or repair its guard.
        active = _state(db).active if AccountStore._configuration_seal(db) is not None else None
        if active is not None:
            resolved = host.model_copy()
            resolved._managed = True
            resolved._knowledge_space_definitions = active.definitions()
        else:
            if maintenance and "KNOWLEDGE_SPACES_JSON" in os.environ:
                raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
            resolved = Settings.from_env()
        AccountStore(resolved)._directories()

    if configured(host):
        try:
            with AccountStore(host, workspace_paths=False)._transaction(
                recovery=recovery, check_bindings=check_bindings,
            ):
                return resolved
        except AccountError:
            if recovery:
                raise
            return resolved
    if maintenance and "KNOWLEDGE_SPACES_JSON" in os.environ:
        raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
    return Settings.from_env()


def select_configuration(host, *, factory=None):
    if not configured(host):
        return host if factory is None else factory(host)
    manager = WorkspaceSettings(host)
    with manager.store._transaction() as (db, identity):
        state = _state(db)
        if factory is not None and state.activate:
            candidate = state.pending
            if candidate is None:
                raise unavailable()
            try:
                _validated(candidate, host)
                application = factory(candidate.settings(host))
            except (AccountError, SpaceError) as error:
                state.error = error.code if isinstance(error, AccountError) else error.category
                state.activate = False
                state.serial += 1
                _save(manager.store, db, identity, state)
            else:
                application.state.configuration_activation = (manager, state.serial)
                return application
        if state.active is not None:
            _validated(state.active, host, require_available=False)
            effective = state.active.settings(host)
        else:
            effective = _legacy_settings(manager, state.baseline)
    return effective if factory is None else factory(effective)


def _legacy_settings(manager, baseline, *, validate_import=False):
    if baseline != "v1.6.0":
        return manager.host
    revision = manager.preview("upgrade", baseline)
    if validate_import:
        _validated(revision, manager.host)
    effective = manager.host.model_copy()
    effective._machine_permissions = revision.permissions
    effective._machine_tools = frozenset(revision.tools)
    return effective


def complete_activation(manager, serial, *, error=None):
    with manager.store._transaction() as (db, identity):
        state = _state(db)
        candidate = state.pending
        if not state.activate or state.serial != serial or candidate is None:
            raise AccountError("configuration_changed", 409)
        if error is None:
            _validated(candidate, manager.host)
            removed = ({space["space_id"] for space in state.active.spaces}
                       if state.active is not None else set())
            removed.difference_update(space["space_id"] for space in candidate.spaces)
            state.retired = sorted(set(state.retired) | removed)
            for grants in candidate.permissions.values():
                for sid in removed:
                    grants.pop(sid, None)
            candidate.tools = sorted({tool for tools in candidate.permissions["mcp_tools"].values() for tool in tools})
            state.previous, state.active, state.pending = state.active, candidate, None
        state.error = error
        state.activate = False
        state.serial += 1
        _save(manager.store, db, identity, state)
