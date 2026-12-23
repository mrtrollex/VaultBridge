"""Registry ownership for serving, stdio and stopped-service operations."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from types import MappingProxyType

from app.core.config import Settings
from app.core.storage_identity import StorageUnavailableError
from app.repositories.semantic import SemanticRepository
from app.repositories.semantic_binding import (
    ExpectedIndexBinding,
    IndexBindingUnavailableError,
    StorageDirectoryIdentity,
)
from app.services.capture import CaptureService
from app.services.duplicate_candidates import DuplicateCandidateService
from app.services.knowledge_hygiene import KnowledgeHygieneService
from app.services.knowledge_query import KnowledgeQueryService
from app.services.knowledge_spaces import (
    DEFAULT_SPACE_ID,
    SpaceError,
    SpaceOwners,
    SpacePolicyResolver,
    SpaceRegistry,
    _PrivateImmutable,
)
from app.services.promotion import PromotionService
from app.services.relationships import RelationshipService
from app.services.semantic_resources import SharedEmbeddingResource, _prepare_model_cache
from app.services.semantic_scheduler import SharedSemanticScheduler
from app.services.semantic_search import SemanticSearchService
from app.services.shared_filesystem_watcher import SharedFilesystemWatcher
from app.services.space_admission import ScopedOperationAdmission
from app.services.space_operations import SpaceOperations
from app.services.space_owners import ImmutableSpaceInspection, _NoSemanticExecution
from app.services.vault import VaultService


class RuntimeSpaceIndexLifecycle(_PrivateImmutable):
    """Single-assignment capability, bound only AFTER final registry ownership.

    This inert shell breaks the owners -> scheduler -> binding -> owners cycle.
    Its identity never changes; finalization adds dispatch state, never replaces
    a bundle or changes authorization. No grants exist before the final owner map.
    """

    __slots__ = ("_attachment",)

    def __init__(self):
        object.__setattr__(self, "_attachment", None)

    def _attach(self, runtime, binding):
        if self._attachment is not None:
            raise RuntimeError("Lifecycle handle already finalized")
        if (not runtime.registry._accepts(binding) or binding._owners.scheduler is not self
                or runtime.scheduler is None):
            raise SpaceError("invalid_scope")
        runtime.scheduler._entry(binding)
        object.__setattr__(self, "_attachment", (runtime, binding))

    def _dispatch(self, method, *args):
        if self._attachment is None:
            raise SpaceError("unavailable_space")
        runtime, binding = self._attachment
        if not runtime.registry._accepts(binding) or binding._owners.scheduler is not self:
            raise SpaceError("invalid_scope")
        if (runtime._profile == "on_demand" and runtime.admission.running
                and method in {"enqueue", "request_full_sync", "retry"}):
            runtime.scheduler.start()
        # Never take scoped admission while acquiring a scheduler lock. These
        # lifecycle calls are separate internal control operations, not reads.
        return getattr(runtime.scheduler, method)(binding, *args)

    def enqueue(self, path):
        return self._dispatch("enqueue", path)

    def request_full_sync(self):
        return self._dispatch("request_full_sync")

    def retry(self):
        return self._dispatch("retry")

    def cancel(self):
        return self._dispatch("cancel")

    def status(self):
        return self._dispatch("status")

    def observe_status(self, cancel=None):
        return self._dispatch("observe_status", cancel)


class _WorkspaceStorage:
    def __init__(self, checks, *, indexing):
        self._root, self._data = checks
        self._indexing = indexing
        self._startup_unavailable = False

    def check_root(self):
        if self._startup_unavailable:
            raise StorageUnavailableError
        self._root()

    def __call__(self):
        self.check_root()
        if self._indexing:
            self._data()

    def omit_when_unavailable(self):
        try:
            self()
        except StorageUnavailableError:
            self._startup_unavailable = True
        return self._startup_unavailable


def _runtime_owners(definition, settings, resource, default_storage, storage_checks, *, bind_default=False):
    enabled = definition.policy.indexing == "enabled"
    default = definition.space_id.value == "default"
    upgrade = settings._v160_storage_receipts is not None
    guard = _WorkspaceStorage(storage_checks, indexing=enabled or upgrade) if storage_checks is not None else None
    root_check = guard.check_root if guard is not None else None
    data_check = storage_checks[1] if storage_checks is not None else None

    def guard_write():
        try:
            guard()
        except StorageUnavailableError:
            raise SpaceError("unavailable_space") from None

    vault = VaultService(vault_root=definition.root_binding, max_note_bytes=settings.max_note_bytes,
                         _write_guard=guard_write if guard is not None else None)
    relationships = RelationshipService(vault)
    storage = default_storage if default and default_storage is not None else (
        StorageDirectoryIdentity(definition.semantic_data_binding, check_mount=data_check)
        if enabled and data_check is not None else None
    )
    # New Desktop indexes have no legacy unbound databases to adopt. Use the
    # same persisted root and space checks as other strictly bound indexes.
    namespace = None
    if enabled:
        namespace = (ExpectedIndexBinding._for_default(definition.root_binding, check_mount=root_check)
                     if default else ExpectedIndexBinding(definition.space_id.value, definition.root_binding,
                                                         _check_mount=root_check))
    legacy = default and not bind_default
    semantic = (SemanticSearchService(
        # Use the exact resolved spelling pinned by the binding, including Windows case.
        vault_root=namespace._root,
        repository=SemanticRepository(
            definition.semantic_data_binding / "semantic-index.sqlite3",
            _expected_binding=None if legacy else namespace,
            _storage_directory=storage,
            _default_binding=namespace if legacy else None,
            _preserve_existing=storage_checks is not None,
            _require_legacy_schema=upgrade or (legacy and settings._split_layout),
        ),
        shared_resource=resource,
        model_name=settings.semantic_model,
        max_note_bytes=settings.max_note_bytes,
        chunk_chars=settings.semantic_chunk_chars,
        chunk_overlap=settings.semantic_chunk_overlap,
        index_batch_size=settings.semantic_index_batch_size,
    ) if enabled else ImmutableSpaceInspection(definition, settings, _runtime=True, _storage_check=data_check))
    # Explicit duplicates disable semantic advice at SpaceOperations. Legacy
    # default dispatch retains its existing optional semantic owner behavior.
    advice = semantic if enabled else _NoSemanticExecution()
    duplicates = DuplicateCandidateService(vault_service=vault, semantic_search_service=advice)
    return SpaceOwners(
        definition=definition, root_identity=vault.root_binding_identity(), vault=vault,
        relationships=relationships,
        query=KnowledgeQueryService(vault_service=vault, relationship_service=relationships,
                                    semantic_search_service=advice),
        duplicates=duplicates, capture=CaptureService(vault), promotion=PromotionService(vault, candidates=duplicates),
        hygiene=KnowledgeHygieneService(vault_service=vault, relationship_service=relationships,
                                       duplicate_candidate_service=duplicates, semantic_search_service=semantic),
        semantic=semantic, scheduler=RuntimeSpaceIndexLifecycle() if enabled and settings._automatic_indexing else None,
        check_storage=guard,
    )


class SpaceRuntime(_PrivateImmutable):
    """One-shot private startup; serialized, retryable shutdown on the same owners.

    compose_space_runtime is inert. start() opens admission after E5 native
    readiness and E4 submission, not after every index becomes ready. Post-shell
    E1/E3 index/content failures remain E4 owner-local paused failures. Structural
    validation/constructor failures are composition-fatal. Native failures roll
    back, retaining the same E5 generation if verified disposal fails.
    """

    __slots__ = ("registry", "resolver", "operations", "admission", "resource", "scheduler", "watcher",
                 "_lifecycle", "_state", "_profile")

    def __init__(self, registry, resource, scheduler, watcher, *, profile="serving"):
        admission = ScopedOperationAdmission()
        resolver = SpacePolicyResolver(registry)
        for name, value in (
            ("registry", registry), ("resolver", resolver), ("admission", admission),
            ("operations", SpaceOperations(resolver, admission)), ("resource", resource),
            ("scheduler", scheduler), ("watcher", watcher), ("_lifecycle", threading.RLock()),
            ("_state", "composed"), ("_profile", profile),
        ):
            object.__setattr__(self, name, value)

    def start(self, *, activate=None):
        with self._lifecycle:
            if self._state != "composed":
                raise RuntimeError("Space runtime cannot be restarted")
            object.__setattr__(self, "_state", "starting")
            gate = threading.Event() if activate is not None else None
            try:
                if self.watcher is not None:
                    self.watcher.start()
                if self.scheduler is not None and self._profile != "on_demand":
                    if gate is None:
                        self.scheduler.start(startup=True)
                    else:
                        self.scheduler.start(startup=True, activation_gate=gate)
                if activate is not None:
                    activate()
                    gate.set()
                self.admission.open()
                object.__setattr__(self, "_state", "running")
            except BaseException:
                # shutdown retries the SAME native generation; it never creates
                # a replacement, even if watcher.start's own rollback failed.
                try:
                    if gate is not None:
                        self.begin_shutdown()
                        gate.set()
                    self.shutdown()
                except BaseException:
                    pass  # Retain stopping/owners; preserve startup's interruption.
                raise
        return self

    def begin_shutdown(self):
        """Fence operations/indexing before the transport closes its ingress."""
        # Fence without waiting for start's lifecycle lock/native acknowledgment.
        # No admission lock is held across any scheduler or native call.
        self.admission.begin_shutdown()
        if self.scheduler is not None:
            self.scheduler.begin_shutdown()
        if self.watcher is not None:
            self.watcher.stop_admission()

    def shutdown(self):
        self.begin_shutdown()
        with self._lifecycle:
            if self._state == "stopped":
                return
            object.__setattr__(self, "_state", "stopping")
            error = None
            try:
                if self.watcher is not None:
                    self.watcher.stop()
            except BaseException as exc:
                error = exc
            scheduler_failed = False
            try:
                if self.scheduler is not None:
                    self.scheduler.shutdown()
            except BaseException as exc:
                scheduler_failed = True
                error = error or exc
            try:
                self.admission.drain()
                # Admitted reads may finish after E4's cached owner cleanup.
                # Verify their retained repository resources before E2/stopped.
                repository_error = None
                for owners in self.registry._owners.values():
                    cleanups = (
                        (getattr(getattr(owners.semantic, "repository", None), "close_initializations", None),
                         {"retry": not scheduler_failed}),
                        (getattr(getattr(owners.semantic, "repository", None), "finish_stopped_storage", None), {}),
                        (getattr(owners.semantic, "close_resources", None), {}),
                        (getattr(owners.vault, "close_scoped_resources", None), {}),
                    )
                    for cleanup, options in cleanups:
                        if cleanup is None:
                            continue
                        try:
                            cleanup(**options)
                        except BaseException as exc:
                            repository_error = repository_error or exc
                if repository_error is not None:
                    raise repository_error
                if error is None and self.resource is not None:
                    self.resource.close()
                    if not self.resource._closed or self.resource._cleanup_failed:
                        raise RuntimeError("Shared embedding resource cleanup is incomplete")
            except BaseException as exc:
                error = error or exc
            if error is not None:
                raise error
            object.__setattr__(self, "_state", "stopped")

    def __enter__(self):
        return self.start()

    def __exit__(self, *args):
        self.shutdown()


def desktop_cache_path(path: Path) -> Path:
    """Use extended-length names only inside the verified local Desktop cache.

    Hub blob and snapshot names can exceed MAX_PATH even on a short drive path.
    Never accept device paths as configuration or change the storage binding.
    """
    if os.name != "nt":
        return path
    if len(path.drive) != 2 or not path.is_absolute() or ".." in path.parts:
        raise StorageUnavailableError
    extended = Path("\\\\?\\" + str(path))
    if not extended.samefile(path):
        raise StorageUnavailableError
    return extended


def compose_space_runtime(settings: Settings, *, verify_storage=False,
                          profile="serving", registry=None, desktop_index=False) -> SpaceRuntime:
    """Validate before allocation; finalize ownership once, then issue grants.

    E2 construction is a lazy shell (no FastEmbedder, cache or inference). E4/E5
    construction also starts no threads. No semantic shell at all if disabled.
    Constructors may reject inaccessible/unsafe E1 paths BEFORE E4 can isolate
    failures: such failures abort composition and close already-built shells.
    """
    registry = registry or SpaceRegistry.from_settings(settings, verify_storage=verify_storage)
    checks = registry._storage_checks
    available = tuple(d for d in registry._definitions if checks is None or d.space_id in checks)
    resource = None
    owners = {}
    try:
        default_storage = None
        enabled = tuple(d for d in available if d.policy.indexing == "enabled")
        if enabled:
            default = next((d for d in enabled if d.space_id.value == "default"), None)
            cache = default or enabled[0]
            prepare_cache = None
            if checks is None:
                cache_parent = StorageDirectoryIdentity(cache.semantic_data_binding)
                if default is not None:
                    default_storage = cache_parent
                cache_storage = StorageDirectoryIdentity(cache.semantic_data_binding / "models")

                def prepare_cache():
                    cache_parent.prepare()
                    cache_storage.prepare()

            def choose_cache():
                # Resolve the shared cache before opening the backend. Loss of
                # the default index mount must not strand healthy workspaces.
                for definition in enabled:
                    try:
                        check = checks[definition.space_id][1]
                        check()
                        parent = StorageDirectoryIdentity(definition.semantic_data_binding, check_mount=check)
                        child = StorageDirectoryIdentity(parent.path / "models")

                        def prepare():
                            parent.prepare()
                            child.prepare()

                        _prepare_model_cache(child.path, prepare)
                        directory = desktop_cache_path(child.path) if desktop_index else child.path
                    except (OSError, StorageUnavailableError, IndexBindingUnavailableError):
                        continue
                    return directory, prepare
                raise StorageUnavailableError

            resource = SharedEmbeddingResource(settings.model_copy(update={
                "semantic_data_path": cache.semantic_data_binding,
            }), _cache_guard=prepare_cache, _choose_cache=choose_cache if checks is not None else None)
        for definition in available:
            owner_checks = checks[definition.space_id] if checks is not None else None
            try:
                owners[definition.space_id] = _runtime_owners(definition, settings, resource, default_storage,
                                                             owner_checks, bind_default=desktop_index)
            except (OSError, StorageUnavailableError, IndexBindingUnavailableError):
                if checks is None:
                    raise
        upgrade = settings._v160_storage_receipts is not None
        if upgrade or settings._split_layout:
            # Refuse the whole HTTP surface before starting a watcher or submitting sync.
            owner = owners.get(DEFAULT_SPACE_ID)
            if owner is None and upgrade:
                raise StorageUnavailableError
            if owner is not None and owner._definition.policy.indexing == "enabled":
                repository = owner.semantic.repository
                # Only split permits a fresh destination. Leave its model loading lazy.
                if upgrade or repository._binding_storage_identity() is not None:
                    repository.validate_expected_binding(allow_initialization=False)
                    repository.approve_index_writes(owner.semantic.index_signature)
        # The only finalization: registry has not escaped and NO binding has
        # been issued. From here onward neither map nor bundles are replaced.
        object.__setattr__(registry, "_owners", MappingProxyType(owners))
        bindings = tuple(registry._binding(sid) for sid, owner in owners.items() if owner.scheduler is not None)
        scheduler = (SharedSemanticScheduler(registry, bindings)
                     if bindings and profile != "maintenance" and settings._automatic_indexing else None)
        watcher = (SharedFilesystemWatcher(registry, bindings, scheduler=scheduler,
                                          debounce_seconds=settings.semantic_watch_debounce_seconds)
                   if scheduler is not None and profile == "serving" and settings.semantic_watch_enabled else None)
        runtime = SpaceRuntime(registry, resource, scheduler, watcher, profile=profile)
        if scheduler is not None:
            for binding in bindings:
                binding._owners.scheduler._attach(runtime, binding)
        return runtime
    except BaseException as error:
        for owner in owners.values():
            if isinstance(owner.semantic, SemanticSearchService):
                owner.semantic.close_synchronization()
        if resource is not None:
            resource.close()
        if isinstance(error, (OSError, ValueError, RuntimeError)):
            # Like the inspection factory, structural constructor failures are
            # configuration errors, never raw host-path-bearing I/O diagnostics.
            raise SpaceError("invalid_configuration") from None
        raise
