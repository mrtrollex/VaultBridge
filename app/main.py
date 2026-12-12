from __future__ import annotations

import asyncio
import logging
import time
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp

from app.api.health import router as health_router
from app.api.knowledge_hygiene import router as knowledge_hygiene_router
from app.api.knowledge_query import router as knowledge_query_router
from app.api.knowledge_spaces import router as knowledge_spaces_router
from app.api.notes import router as notes_router
from app.api.read_openapi import install_read_openapi
from app.api.relationships import router as relationships_router
from app.api.search import router as search_router
from app.core.config import Settings
from app.core.logging import configure_application_logging, log_event
from app.core.observability import RequestObservabilityMiddleware
from app.core.ui_session import UISessionNoStoreMiddleware
from app.mcp_http import create_mcp_http_transport
from app.read_execution import run_read
from app.services.account_state import AccountError
from app.services.adapter_composition import legacy_operations
from app.services.duplicate_candidates import DuplicateCandidateService
from app.services.filesystem_watcher import SemanticFilesystemWatcher
from app.services.indexer import BackgroundSemanticIndexer
from app.services.knowledge_hygiene import KnowledgeHygieneService
from app.services.knowledge_spaces import SpaceError
from app.services.rate_limiter import FixedWindowRateLimiter
from app.services.relationships import RelationshipService
from app.services.semantic_search import (
    SemanticSearchService,
    semantic_search_service_from_settings,
)
from app.services.space_runtime import compose_space_runtime
from app.services.vault import (
    NoteConflictError,
    NoteNotFoundError,
    NoteTooLargeError,
    VaultService,
    VaultServiceError,
    VaultValidationError,
)
from app.services.workspace_settings import bootstrap_settings, complete_activation, select_configuration
from app.ui.account import AccountUI
from app.ui.named_fence import NamedUIFence
from app.ui.named_router import router as named_ui_router
from app.ui.router import router as ui_router

APP_TITLE = "VaultBridge"
APP_VERSION = "1.6.0"
APP_DESCRIPTION = "Self-hosted REST and semantic search API for an Obsidian vault."

configure_application_logging()
logger = logging.getLogger("vaultbridge.application")


class VaultBridgeApplication(FastAPI):
    """Keep request observability outside FastAPI's server-error boundary."""

    def build_middleware_stack(self) -> ASGIApp:
        application = UISessionNoStoreMiddleware(super().build_middleware_stack(),
            named=self.state.settings.knowledge_spaces_json is not None)
        return RequestObservabilityMiddleware(application)


@asynccontextmanager
async def lifespan(application: FastAPI):
    if getattr(application.state, "space_runtime", None) is not None:
        async with named_lifespan(application):
            yield
        return
    operations = getattr(application.state, "space_operations", None)
    admission = operations._admission if operations is not None else None
    semantic_indexer: BackgroundSemanticIndexer = application.state.semantic_indexer
    semantic_watcher: SemanticFilesystemWatcher | None = getattr(
        application.state,
        "semantic_watcher",
        None,
    )
    mcp_server = getattr(application.state, "mcp_server", None)
    mcp_sessions = AsyncExitStack()
    await mcp_sessions.__aenter__()
    started_at = time.perf_counter()
    log_event(
        logger,
        logging.INFO,
        "application_starting",
        "VaultBridge application is starting",
    )
    try:
        semantic_indexer.start()
        if semantic_watcher is not None:
            semantic_watcher.start()
        if mcp_server is not None:
            await mcp_sessions.enter_async_context(mcp_server.session_manager.run())
    except BaseException as exc:
        if admission is not None:
            admission.begin_shutdown()
        log_event(
            logger,
            logging.ERROR,
            "application_start_failed",
            "VaultBridge application startup failed",
            exc_info=(type(exc), exc, exc.__traceback__),
            error_type=type(exc).__name__,
        )
        try:
            await mcp_sessions.aclose()
        finally:
            try:
                if semantic_watcher is not None:
                    await asyncio.to_thread(semantic_watcher.stop)
            finally:
                if admission is not None:
                    await asyncio.to_thread(admission.drain)
                await asyncio.to_thread(semantic_indexer.shutdown)
        raise
    log_event(
        logger,
        logging.INFO,
        "application_started",
        "VaultBridge application started",
        duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
        full_sync_required=semantic_indexer.requires_full_sync,
    )
    try:
        yield
    finally:
        if admission is not None:
            admission.begin_shutdown()
        shutdown_started_at = time.perf_counter()
        log_event(
            logger,
            logging.INFO,
            "application_stopping",
            "VaultBridge application is stopping",
        )
        shutdown_error: BaseException | None = None
        try:
            await mcp_sessions.aclose()
        except BaseException as exc:
            shutdown_error = exc
        if semantic_watcher is not None:
            try:
                await asyncio.to_thread(semantic_watcher.stop)
            except BaseException as exc:
                shutdown_error = exc
        try:
            if admission is not None:
                await asyncio.to_thread(admission.drain)
            await asyncio.to_thread(semantic_indexer.shutdown)
        except BaseException as exc:
            shutdown_error = shutdown_error or exc
        if shutdown_error is not None:
            log_event(
                logger,
                logging.ERROR,
                "application_shutdown_failed",
                "VaultBridge application shutdown failed",
                exc_info=(
                    type(shutdown_error),
                    shutdown_error,
                    shutdown_error.__traceback__,
                ),
                error_type=type(shutdown_error).__name__,
            )
            raise shutdown_error
        log_event(
            logger,
            logging.INFO,
            "application_stopped",
            "VaultBridge application stopped",
            duration_ms=round((time.perf_counter() - shutdown_started_at) * 1000, 3),
        )


@asynccontextmanager
async def named_lifespan(application: FastAPI):
    """The parent owns one generation; MCP only owns its ingress/sessions."""
    runtime = application.state.space_runtime
    sessions = AsyncExitStack()
    activation = getattr(application.state, "configuration_activation", None)
    if activation is not None:
        application.state.configuration_activation = None
    try:
        server = application.state.mcp_server
        if activation is not None:
            if server is not None:
                await sessions.enter_async_context(server.session_manager.run())
            await run_read(lambda _cancel: runtime.start(activate=lambda: complete_activation(*activation)))
            activation = None
        else:
            # Drain even when ASGI startup is cancelled during a native readiness call.
            await run_read(lambda _cancel: runtime.start())
            if server is not None:
                await sessions.enter_async_context(server.session_manager.run())
        yield
    except Exception:
        if activation is not None:
            try:
                await run_read(lambda _cancel: complete_activation(*activation, error="startup_rejected"))
            except AccountError:
                # Another generation can have consumed or replaced this pending revision.
                pass
        raise
    finally:
        runtime.begin_shutdown()
        try:
            await sessions.aclose()
        finally:
            await run_read(lambda _cancel: runtime.shutdown())


def _application(settings, operations, *, configuration_host=None):
    application = VaultBridgeApplication(
        title=APP_TITLE, version=APP_VERSION, description=APP_DESCRIPTION,
        docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan,
    )
    application.state.settings = settings
    application.state.space_operations = operations
    application.state.mcp_server = None
    application.add_middleware(NamedUIFence, named=settings.knowledge_spaces_json is not None)
    application.add_middleware(AccountUI, settings=settings, configuration_host=configuration_host)
    application.add_exception_handler(VaultServiceError, handle_vault_service_error)
    for router in (health_router, notes_router, relationships_router, knowledge_hygiene_router,
                   knowledge_query_router, search_router,
                   named_ui_router if settings.knowledge_spaces_json is not None else ui_router):
        application.include_router(router)
    if settings.knowledge_spaces_json is not None or settings._managed:
        application.include_router(knowledge_spaces_router)
    install_read_openapi(application)
    return application


def _runtime_application(settings, rate_limiter, *, configuration_host):
    runtime = compose_space_runtime(settings, verify_storage=True)
    application = _application(settings, runtime.operations, configuration_host=configuration_host)
    application.state.space_runtime = runtime
    application.state.rate_limiter = rate_limiter or FixedWindowRateLimiter(
        requests=settings.rate_limit_requests, window_seconds=settings.rate_limit_window_seconds,
        max_clients=settings.rate_limit_max_clients,
    )
    try:
        if settings.mcp_http_enabled:
            server, transport = create_mcp_http_transport(
                settings=settings, space_operations=runtime.operations,
                rate_limiter=application.state.rate_limiter,
            )
            application.state.mcp_server = server
            application.mount("/", transport, name="mcp-http")
    except BaseException:
        # Constructors are inert, but retain this generation if cleanup fails.
        runtime.shutdown()
        raise
    return application


def _state_recovery_application(settings):
    application = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    application.add_middleware(AccountUI, settings=settings, configuration_host=settings)
    from app.api.health import liveness

    application.add_api_route("/health/live", liveness)

    @application.get("/health/ready")
    async def unavailable_readiness():
        return JSONResponse({"ready": False}, status_code=503)

    @application.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
    async def unavailable_configuration():
        return JSONResponse({"detail": "state_unavailable"}, status_code=503, headers={"Cache-Control": "no-store"})

    return application


async def handle_vault_service_error(_request: Request, exc: VaultServiceError) -> JSONResponse:
    status_codes = {
        VaultValidationError: status.HTTP_400_BAD_REQUEST,
        NoteNotFoundError: status.HTTP_404_NOT_FOUND,
        NoteConflictError: status.HTTP_409_CONFLICT,
        NoteTooLargeError: 413,
    }
    return JSONResponse(status_code=status_codes[type(exc)], content={"detail": str(exc)})


def create_app(
    *,
    settings: Settings | None = None,
    duplicate_candidate_service: DuplicateCandidateService | None = None,
    semantic_search_service: SemanticSearchService | None = None,
    semantic_indexer: BackgroundSemanticIndexer | None = None,
    semantic_watcher: SemanticFilesystemWatcher | None = None,
    rate_limiter: FixedWindowRateLimiter | None = None,
    relationship_service: RelationshipService | None = None,
    vault_service: VaultService | None = None,
    knowledge_hygiene_service: KnowledgeHygieneService | None = None,
) -> FastAPI:
    app_settings = bootstrap_settings(settings)
    injected = any(owner is not None for owner in (
        duplicate_candidate_service, semantic_search_service, semantic_indexer, semantic_watcher,
        relationship_service, vault_service, knowledge_hygiene_service,
    ))
    if not injected:
        try:
            return select_configuration(app_settings, factory=lambda effective: _runtime_application(
                effective, rate_limiter, configuration_host=app_settings,
            ))
        except AccountError:
            return _state_recovery_application(app_settings)
    if app_settings.knowledge_spaces_json is not None:
        raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
    # Retain explicitly injected compatibility owners for callers of this factory.
    app_semantic_search_service = (
        semantic_search_service
        if semantic_search_service is not None
        else semantic_search_service_from_settings(app_settings)
    )
    app_vault_service = (
        vault_service
        if vault_service is not None
        else VaultService(vault_root=app_settings.vault_path, max_note_bytes=app_settings.max_note_bytes)
    )
    app_duplicate_candidate_service = (
        duplicate_candidate_service
        if duplicate_candidate_service is not None
        else DuplicateCandidateService(
            vault_service=app_vault_service,
            semantic_search_service=app_semantic_search_service,
        )
    )
    app_relationship_service = (
        relationship_service
        if relationship_service is not None
        else RelationshipService(app_vault_service)
    )
    app_knowledge_hygiene_service = (
        knowledge_hygiene_service
        if knowledge_hygiene_service is not None
        else KnowledgeHygieneService(
            vault_service=app_vault_service,
            relationship_service=app_relationship_service,
            duplicate_candidate_service=app_duplicate_candidate_service,
            semantic_search_service=app_semantic_search_service,
        )
    )
    app_semantic_indexer = (
        semantic_indexer
        if semantic_indexer is not None
        else BackgroundSemanticIndexer(
            app_semantic_search_service.sync,
            app_semantic_search_service.sync_paths,
        )
    )
    app_rate_limiter = (
        rate_limiter
        if rate_limiter is not None
        else FixedWindowRateLimiter(
            requests=app_settings.rate_limit_requests,
            window_seconds=app_settings.rate_limit_window_seconds,
            max_clients=app_settings.rate_limit_max_clients,
        )
    )
    app_semantic_watcher = semantic_watcher
    if app_semantic_watcher is None and app_settings.semantic_watch_enabled:
        app_semantic_watcher = SemanticFilesystemWatcher(
            vault_service=app_vault_service,
            semantic_indexer=app_semantic_indexer,
            semantic_data_path=app_settings.semantic_data_path,
            debounce_seconds=app_settings.semantic_watch_debounce_seconds,
        )

    operations = legacy_operations(
        app_settings, indexer=app_semantic_indexer, vault=app_vault_service, semantic=app_semantic_search_service,
        relationships=app_relationship_service, duplicates=app_duplicate_candidate_service,
        hygiene=app_knowledge_hygiene_service,
    )
    application = _application(app_settings, operations)
    application.state.duplicate_candidate_service = app_duplicate_candidate_service
    application.state.semantic_search_service = app_semantic_search_service
    application.state.semantic_indexer = app_semantic_indexer
    application.state.semantic_watcher = app_semantic_watcher
    application.state.rate_limiter = app_rate_limiter
    application.state.relationship_service = app_relationship_service
    application.state.vault_service = app_vault_service
    application.state.knowledge_hygiene_service = app_knowledge_hygiene_service
    if app_settings.mcp_http_enabled:
        mcp_server, mcp_http_app = create_mcp_http_transport(
            settings=app_settings,
            vault_service=app_vault_service,
            semantic_search_service=app_semantic_search_service,
            duplicate_candidate_service=app_duplicate_candidate_service,
            relationship_service=app_relationship_service,
            knowledge_hygiene_service=app_knowledge_hygiene_service,
            semantic_indexer=app_semantic_indexer,
            rate_limiter=app_rate_limiter,
            space_operations=application.state.space_operations,
        )
        application.state.mcp_server = mcp_server
        application.mount("/", mcp_http_app, name="mcp-http")
    return application


app = create_app()
