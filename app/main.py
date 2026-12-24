from __future__ import annotations

import os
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
from app.core.logging import configure_application_logging
from app.core.observability import RequestObservabilityMiddleware
from app.mcp_http import create_mcp_http_transport
from app.read_execution import run_read
from app.services.account_state import AccountError
from app.services.knowledge_spaces import SpaceError
from app.services.rate_limiter import FixedWindowRateLimiter
from app.services.space_runtime import compose_space_runtime
from app.services.vault import (
    NoteConflictError,
    NoteNotFoundError,
    NoteTooLargeError,
    VaultServiceError,
    VaultValidationError,
)
from app.services.workspace_settings import (
    V160_APPROVAL,
    bootstrap_settings,
    complete_activation,
    select_configuration,
    v160_http_settings,
)
from app.ui.account import AccountUI

APP_TITLE = "VaultBridge"
APP_VERSION = "1.7.1"
APP_DESCRIPTION = "Self-hosted REST and semantic search API for an Obsidian vault."

configure_application_logging()


class VaultBridgeApplication(FastAPI):
    """Keep request observability outside FastAPI's server-error boundary."""

    def build_middleware_stack(self) -> ASGIApp:
        return RequestObservabilityMiddleware(super().build_middleware_stack())


@asynccontextmanager
async def lifespan(application: FastAPI):
    """The parent owns one generation; MCP only owns its ingress/sessions."""
    runtime = application.state.space_runtime
    if runtime is None:
        yield
        return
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
    application.state.space_runtime = None
    application.state.space_operations = operations
    application.state.mcp_server = None
    application.add_middleware(AccountUI, settings=settings, configuration_host=configuration_host)
    if operations is None:
        _install_recovery_routes(application)
        return application
    application.add_exception_handler(VaultServiceError, handle_vault_service_error)
    for router in (health_router, notes_router, relationships_router, knowledge_hygiene_router,
                   knowledge_query_router, search_router):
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


def _install_recovery_routes(application):
    from app.api.health import liveness

    application.add_api_route("/health/live", liveness)

    @application.get("/health/ready")
    async def unavailable_readiness():
        return JSONResponse({"ready": False}, status_code=503)

    @application.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
    async def unavailable_configuration():
        return JSONResponse({"detail": "state_unavailable"}, status_code=503, headers={"Cache-Control": "no-store"})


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
    rate_limiter: FixedWindowRateLimiter | None = None,
) -> FastAPI:
    if settings is None and V160_APPROVAL in os.environ:
        try:
            approved = v160_http_settings(os.environ)
            return _runtime_application(approved, rate_limiter, configuration_host=approved)
        except Exception:
            # Do not expose configuration validation inputs or retry another authority.
            return _application(Settings(), None)
    host = bootstrap_settings(settings)
    try:
        return select_configuration(host, factory=lambda effective: _runtime_application(
            effective, rate_limiter, configuration_host=host,
        ))
    except (AccountError, SpaceError) as error:
        if isinstance(error, SpaceError) and (not host._split_layout or error.category != "invalid_configuration"):
            raise
        return _application(host, None, configuration_host=host)


app = create_app()
