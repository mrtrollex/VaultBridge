from __future__ import annotations

from fastapi import Depends, Header, Request

from app.core.config import Settings
from app.core.http_security import enforce_peer_rate_limit, verify_bearer_authorization
from app.services.rate_limiter import FixedWindowRateLimiter
from app.services.space_operations import SpaceOperations


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_space_operations(request: Request) -> SpaceOperations:
    operations = request.app.state.space_operations
    if getattr(request.state, "machine_authenticated", False):
        return operations.for_machine(request.app.state.settings._machine_permissions, "rest")
    return operations


def get_rate_limiter(request: Request) -> FixedWindowRateLimiter:
    return request.app.state.rate_limiter


def enforce_rate_limit(
    request: Request,
    settings: Settings = Depends(get_settings),
    rate_limiter: FixedWindowRateLimiter = Depends(get_rate_limiter),
) -> None:
    client_id = request.client.host if request.client is not None else "unknown-peer"
    enforce_peer_rate_limit(client_id, settings, rate_limiter)


def require_auth(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    request: Request = None,
) -> None:
    verify_bearer_authorization(authorization, settings)
    if request is not None:
        request.state.machine_authenticated = True


PROTECTED_ROUTE_DEPENDENCIES = (
    Depends(enforce_rate_limit),
    Depends(require_auth),
)
