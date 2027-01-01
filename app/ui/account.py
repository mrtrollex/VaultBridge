"""Canonical HTTPS boundary for the local administrator UI and its private endpoints."""

import asyncio
import hashlib
import hmac
import re
from pathlib import Path
from threading import BoundedSemaphore

from starlette._utils import get_route_path
from starlette.exceptions import HTTPException
from starlette.requests import ClientDisconnect, Request
from starlette.responses import FileResponse, JSONResponse, RedirectResponse

from app.core.browser_requests import account_origin, is_ui_json_request
from app.read_execution import run_read
from app.services.account_state import (
    TOKEN_PATTERN,
    AccountError,
    AccountStore,
    _digest,
    authenticated_required,
    password_bytes,
    valid_username,
)
from app.services.frontmatter import FrontmatterParser
from app.services.knowledge_spaces import Capability, SpaceError, SpaceId, WriteScope
from app.services.rate_limiter import FixedWindowRateLimiter
from app.services.workspace_settings import WorkspaceSettings, configured
from app.space_read_transport import InvalidReadRequest, execute_scoped, public_error, selection, strict_json
from app.ui.quick_capture import _MAX_BODY_BYTES, capture_request, capture_response

_UI_ROOT = Path(__file__).resolve().parent
_ASSET_ROOT = _UI_ROOT / "assets"

UI_CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)
UI_SECURITY_HEADERS = {
    "Content-Security-Policy": UI_CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


_PREFIX = "/ui/account"
_COOKIE = "__Host-vaultbridge-admin"
_HEADERS = {**UI_SECURITY_HEADERS, "Cache-Control": "no-store"}
_FIELDS = {
    "setup": {"proof", "username", "password"},
    "login": {"username", "password", "remember"},
    "password": {"current", "password"},
    "logout": set(),
    "import": {"serial", "baseline", "mounts", "preview_token"},
    "save": {"serial", "spaces", "features", "hosts", "origins", "mounts"},
    "preferences": {"serial", "labels", "capture"},
    "activate": {"serial"},
    "discard": {"serial"},
    "recover_configuration": {"serial"},
    "permissions": {"serial", "decision", "grants", "current"},
    "provision": {"serial", "current"},
}
_CONFIGURATION_ACTIONS = {
    "preferences",
    "configuration", "import", "save", "activate", "discard", "recover_configuration", "permissions", "provision",
}
_ASSETS = {
    _PREFIX + "/": (_UI_ROOT / "account.html", "text/html"),
    _PREFIX + "/account.js": (_ASSET_ROOT / "account.js", "text/javascript"),
    _PREFIX + "/settings": (_UI_ROOT / "workspace_settings.html", "text/html"),
    _PREFIX + "/integrations": (_UI_ROOT / "workspace_settings.html", "text/html"),
    _PREFIX + "/workspace-settings.js": (_ASSET_ROOT / "workspace-settings.js", "text/javascript"),
}
_BODY_LIMIT = 4096
_LIBRARY = {"spaces", "index", "list", "literal", "related", "query", "read",
            "links", "backlinks", "hygiene", "capture"}
_MEDIA = {"css": "text/css", "js": "text/javascript", "webp": "image/webp"}
for _asset in ("library.js", "library.css", "theme.js", "markdown.js", "quick-capture.js", "scoped-client.js",
               "coverage.js", "hygiene.js", "navigation.js", "vaultbridge-logo.webp"):
    _ASSETS[_PREFIX + "/" + _asset] = (_ASSET_ROOT / _asset, _MEDIA[_asset.split(".")[-1]])
_HASH_CONCURRENCY = 2


def _capture_access(resolver, space_id):
    """Check the running policy for an already readable space without writing."""
    try:
        resolver.authorize_write(WriteScope(SpaceId(space_id)), Capability.CAPTURE)
    except SpaceError as error:
        if error.category == "unknown_or_denied_space":
            return "read_only"
        if error.category == "unsupported_capability":
            return "unsupported"
        raise
    return "allowed"


def _session_csrf(token):
    return hashlib.sha256(("csrf:" + token).encode("ascii")).hexdigest() if token else None


def _safe_equals(expected, value):
    return expected is not None and value is not None and value.isascii() and hmac.compare_digest(expected, value)


def _token(request):
    # Reject duplicate cookie values rather than depending on header/dictionary order.
    values = [value.strip() for header in request.headers.getlist("cookie")
              for part in header.split(";") for name, sep, value in [part.strip().partition("=")]
              if sep and name == _COOKIE]
    if len(values) == 1 and TOKEN_PATTERN.fullmatch(values[0]):
        return values[0]
    return None


async def _payload(request, action):
    limit = 49152 if action in _CONFIGURATION_ACTIONS else _BODY_LIMIT
    if action in _LIBRARY:
        limit = _MAX_BODY_BYTES if action == "capture" else 65536
    if not is_ui_json_request(request):
        raise AccountError("invalid_content_type", 415)
    lengths = request.headers.getlist("content-length")
    if lengths and (len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,10}", lengths[0])):
        raise AccountError("invalid_request", 400)
    if lengths and int(lengths[0]) > limit:
        raise AccountError("request_too_large", 413)
    raw = bytearray()
    try:
        async with asyncio.timeout(5):
            async for chunk in request.stream():
                if len(raw) + len(chunk) > limit:
                    raise AccountError("request_too_large", 413)
                raw.extend(chunk)
    except TimeoutError:
        raise AccountError("request_timeout", 408) from None
    try:
        data = strict_json(bytes(raw))
    except InvalidReadRequest:
        raise AccountError("invalid_request", 422) from None
    if type(data) is not dict or (action not in _LIBRARY and set(data) != _FIELDS[action]):
        raise AccountError("invalid_request", 422)
    return data


class AccountUI:
    def __init__(self, app, *, settings, configuration_host=None):
        self.settings = settings
        self.app = app
        self.origin, self.host = account_origin(settings)
        configuration_host = configuration_host or settings
        self.store = AccountStore(configuration_host) if self.origin is not None else None
        self.configuration = WorkspaceSettings(configuration_host) if configured(configuration_host) else None
        self.generation = settings._managed_revision
        self.capture_enabled = settings.dashboard_quick_capture_enabled
        self.requests = BoundedSemaphore(8)
        self.hashes = BoundedSemaphore(_HASH_CONCURRENCY)
        # One global bucket per operation class protects the single account
        # even if callers rotate addresses or a trusted proxy aggregates them.
        self.throttles = {
            "setup": FixedWindowRateLimiter(requests=6, window_seconds=60, max_clients=1),
            "login": FixedWindowRateLimiter(requests=12, window_seconds=60, max_clients=1),
            "password": FixedWindowRateLimiter(requests=6, window_seconds=60, max_clients=1),
        }

    async def __call__(self, scope, receive, send):
        if scope["type"] not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return
        path = get_route_path(scope)
        if (scope["type"] == "http" and self.settings.knowledge_spaces_json is not None
                and path in {"/api/v1/knowledge/spaces", "/api/v1/knowledge/spaces/status"}):
            if scope["method"] != "GET":
                await JSONResponse({"detail": "Method Not Allowed"}, status_code=405,
                                   headers={**_HEADERS, "Allow": "GET"})(scope, receive, send)
                return
            original_send = send

            async def no_store(message):
                if message["type"] == "http.response.start":
                    from starlette.datastructures import MutableHeaders
                    MutableHeaders(scope=message)["Cache-Control"] = "no-store"
                await original_send(message)

            send = no_store
        shell = path == "/ui" or path.startswith("/ui/")
        if not shell:
            if self.configuration is not None and path != "/health/live" and scope["type"] == "http":
                try:
                    await run_read(lambda _cancel: self.configuration.require_generation(self.generation))
                except AccountError as error:
                    response = JSONResponse({"detail": error.code}, status_code=error.status, headers=_HEADERS)
                    await response(scope, receive, send)
                    return
            await self.app(scope, receive, send)
            return
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        request = Request(scope, receive)
        try:
            response = await self.route(request, path)
        except ClientDisconnect:
            return
        except AccountError as error:
            response = JSONResponse({"detail": error.code}, status_code=error.status, headers=_HEADERS)
        await response(scope, receive, send)

    async def route(self, request, path):
        if self.store is None or (path not in {"/ui", "/ui/", _PREFIX} and not path.startswith(_PREFIX + "/")):
            raise AccountError("not_found", 404)
        headers = request.headers
        if request.scope["scheme"] != "https" or headers.getlist("host") != [self.host]:
            raise AccountError("canonical_https_required", 403)
        if path in _ASSETS or path in {_PREFIX, "/ui", "/ui/"}:
            if request.method not in {"GET", "HEAD"}:
                return self.method_denied("GET, HEAD")
            if path == "/ui":
                return RedirectResponse("ui/", headers=_HEADERS)
            if path == _PREFIX:
                return RedirectResponse("account/", headers=_HEADERS)
            if path == "/ui/":
                return FileResponse(_UI_ROOT / "library.html", media_type="text/html", headers=_HEADERS)
            file, media_type = _ASSETS[path]
            return FileResponse(file, media_type=media_type, headers=_HEADERS)
        action = path.removeprefix(_PREFIX + "/api/")
        if action in {"status", "configuration"}:
            method = "GET"
        elif action in _FIELDS or action in _LIBRARY:
            method = "POST"
        else:
            raise AccountError("not_found", 404)
        if request.method != method:
            return self.method_denied(method)
        origins = headers.getlist("origin")
        if (headers.getlist("x-vaultbridge-account-request") != ["1"]
                or headers.getlist("sec-fetch-site") not in ([], ["same-origin"])
                or (origins != [self.origin] and (origins or method == "POST"))
                or headers.getlist("authorization")):
            raise AccountError("invalid_account_request", 403)
        if not self.requests.acquire(blocking=False):
            return self.busy()
        try:
            if action in {"setup", "login"}:
                decision = self.throttles[action].check("account")
                if not decision.allowed:
                    return self.busy(decision.retry_after_seconds)
            values = headers.getlist("x-vaultbridge-account-csrf")
            csrf = values[0] if len(values) == 1 and re.fullmatch(r"[0-9a-f]{64}", values[0]) else None
            token = _token(request)
            if action in _LIBRARY and (request.query_params or not _safe_equals(_session_csrf(token), csrf)):
                raise authenticated_required()
            data = {} if method == "GET" else await _payload(request, action)
            if action == "configuration":
                baselines = request.query_params.getlist("baseline")
                if (set(request.query_params) - {"baseline"} or len(baselines) > 1
                        or (baselines and baselines[0] not in {"v1.6.0", "development"})):
                    raise AccountError("invalid_upgrade_baseline", 422)
                data["baseline"] = baselines[0] if baselines else "v1.6.0"
            if action in _LIBRARY:
                return await run_read(
                    lambda cancel: self.library(request.app.state, action, data, _digest(token), cancel),
                    disconnected=None if action == "capture" else request.is_disconnected,
                )
            if action == "preferences":
                runtime = request.app.state.space_runtime
                if runtime is None or request.app.state.space_operations is None or not runtime.admission.running:
                    raise AccountError("state_unavailable", 503)
            return await run_read(lambda _cancel: self.execute(action, data, token, csrf))
        finally:
            self.requests.release()

    def library(self, state, action, data, digest, cancel):
        self.store.require_session(digest)
        active, serial = self.configuration.require_generation(self.generation) if self.configuration else (None, 0)
        # Until the first activation the running host configuration still owns capture.
        enabled = active.features["dashboard_quick_capture_enabled"] if active else self.capture_enabled
        operations = getattr(state, "space_operations", None)
        if operations is None:
            raise AccountError("state_unavailable", 503)
        try:
            if action == "spaces" and not data:
                spaces = operations.readable_spaces()
                if active is not None:
                    labels = {s["space_id"]: s["label"] for s in active.spaces if "label" in s}
                    spaces = [{**s, "label": labels[s["space_id"]]} if s["space_id"] in labels else s
                              for s in spaces]
                result = {"spaces": spaces, "capture": enabled, "capture_access": {
                    space["space_id"]: _capture_access(state.space_runtime.resolver, space["space_id"])
                    for space in spaces if enabled
                }}
            elif action == "index" and set(data) == {"spaces"}:
                scope = selection("list", data)
                result = {"spaces": operations.selected_space_status(scope, cancel=cancel)}
            elif action in {"spaces", "index"} or (action == "query" and "spaces" not in data):
                raise InvalidReadRequest()
            elif action == "capture":
                if not enabled:
                    raise HTTPException(404, "capture_disabled")
                scope, payload = capture_request(data)
                result = capture_response(operations.scoped_capture(scope, payload))
            else:
                result = execute_scoped(operations, action, data, cancel=cancel)
                if action == "read":
                    content = result["result"]["content"]
                    front = FrontmatterParser.parse(content)
                    if front.state == "valid":
                        title = front.metadata.get("title")
                        result["result"].update(
                            title=title if isinstance(title, str) else None,
                            frontmatter=content[:front.body_offset],
                        )
            response = JSONResponse(result, headers=_HEADERS)
        except HTTPException as error:
            response = JSONResponse({"detail": error.detail}, status_code=error.status_code, headers=_HEADERS)
        except Exception as error:
            code, status, _ = public_error(error)
            if action == "capture" and status == 500:
                code, status = "commit_unknown", 503
            response = JSONResponse({"detail": code}, status_code=status, headers=_HEADERS)
        if action != "capture":
            self.store.require_session(digest)
        # Even a denied list can tell this authenticated tab it missed a settings change.
        response.headers["X-VaultBridge-Settings-Serial"] = str(serial)
        return response

    @staticmethod
    def busy(delay=1):
        return JSONResponse({"detail": "try_again"}, status_code=429,
                            headers={**_HEADERS, "Retry-After": str(delay)})

    @staticmethod
    def method_denied(allow):
        return JSONResponse({"detail": "method_not_allowed"}, status_code=405,
                            headers={**_HEADERS, "Allow": allow})

    def execute(self, action, data, token, csrf):
        digest = _digest(token) if token else None
        if action == "status":
            status = self.store.status(digest)
            if status["phase"] == "account":
                status["csrf"] = _session_csrf(token)
            return JSONResponse(status, headers=_HEADERS)
        if action in _CONFIGURATION_ACTIONS:
            if not _safe_equals(_session_csrf(token), csrf):
                raise authenticated_required()
            return self.execute_configuration(action, data, digest)
        if action in {"logout", "password"} and not _safe_equals(_session_csrf(token), csrf):
            raise authenticated_required()
        if action == "password":
            # Only a CSRF-bound live session shares the administrator's allowance.
            self.store.require_session(digest)
            decision = self.throttles[action].check("account")
            if not decision.allowed:
                return self.busy(decision.retry_after_seconds)
        if action == "logout":
            self.store.logout(digest)
            # Server revocation is authoritative. A delayed response must not
            # delete a cookie issued by a subsequent sign-in.
            return JSONResponse({"ok": True}, headers=_HEADERS)
        if not self.hashes.acquire(blocking=False):
            return self.busy()
        try:
            return self.verify(action, data, digest, csrf)
        finally:
            self.hashes.release()

    def execute_configuration(self, action, data, digest):
        if self.configuration is None:
            raise AccountError("state_unavailable", 503)
        if action != "provision" and not (action == "permissions" and data["decision"] == "expand"):
            result = self.configuration.execute(action, data, digest, generation=self.generation)
            return JSONResponse(result, headers=_HEADERS)
        self.store.require_session(digest)
        decision = self.throttles["password"].check("account")
        if not decision.allowed:
            return self.busy(decision.retry_after_seconds)
        if not self.hashes.acquire(blocking=False):
            return self.busy()
        try:
            password = password_bytes(data["current"])
            return JSONResponse(self.configuration.execute(action, data, digest, password=password), headers=_HEADERS)
        finally:
            self.hashes.release()

    def verify(self, action, data, digest, csrf):
        if action == "setup":
            proof = data["proof"]
            if type(proof) is not str or TOKEN_PATTERN.fullmatch(proof) is None:
                raise AccountError("invalid_setup_proof", 403)
            self.store.claim(proof, valid_username(data["username"]), password_bytes(data["password"], new=True))
        elif action == "password":
            self.store.change_password(
                digest, password_bytes(data["current"]), password_bytes(data["password"], new=True),
            )
        else:
            if type(data["remember"]) is not bool:
                raise AccountError("invalid_request", 422)
            token, max_age = self.store.login(
                valid_username(data["username"]), password_bytes(data["password"]), data["remember"], digest, csrf,
            )
            response = JSONResponse({"ok": True}, headers=_HEADERS)
            response.set_cookie(_COOKIE, token, secure=True, httponly=True, samesite="strict", max_age=max_age)
            return response
        return JSONResponse({"ok": True}, headers=_HEADERS)
