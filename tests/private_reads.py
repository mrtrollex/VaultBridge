"""Explicit test composition for Slice A. No production entry point calls it."""

from app.services.adapter_composition import validate_private_operations


def create_private_read_app(*, settings, operations, rate_limiter=None, **raw_owners):
    from app.main import _application
    from app.services.rate_limiter import FixedWindowRateLimiter

    validate_private_operations(operations, settings=settings, **raw_owners)
    application = _application(settings, operations)
    application.state.rate_limiter = rate_limiter or FixedWindowRateLimiter(
        requests=settings.rate_limit_requests, window_seconds=settings.rate_limit_window_seconds,
        max_clients=settings.rate_limit_max_clients,
    )
    return application
