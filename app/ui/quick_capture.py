"""Private named Dashboard adapter for the existing scoped capture owner."""

import logging
from datetime import UTC, datetime
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool

from app.api.dependencies import enforce_rate_limit
from app.core.logging import log_event
from app.core.ui_session import (
    UI_SESSION_COOKIE_NAME,
    guard_named_ui_request,
    is_ui_json_request,
    named_session_access,
)
from app.services.knowledge_spaces import SpaceError, SpaceId, WriteScope
from app.space_read_transport import InvalidReadRequest, public_error, strict_json

CAPTURE_PATH = "/ui/capture"
# Allows even escaped JSON for the domain's bounded UTF-8 fields.
_MAX_BODY_BYTES = 512 * 1024
_REQUIRED = {"space_id", "capture_id", "title"}
_OPTIONAL = {"content", "source", "tags"}
_FAILURES = {"invalid_request": 422, "size_limit": 413, "conflict": 409,
             "unsafe_destination": 409, "write_unavailable": 503, "commit_unknown": 503}
_logger = logging.getLogger(__name__)


def capture_enabled(request):
    return request.app.state.settings.dashboard_quick_capture_enabled and request.url.scheme == "https"


def _is_source_url(value):
    if type(value) is not str or any(char.isspace() or ord(char) < 32 or char in "\\\x7f" for char in value):
        return False
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        return False
    return (parsed.scheme in {"http", "https"} and bool(parsed.hostname)
            and parsed.username is None and (port is None or port > 0))


async def _request_data(request):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > _MAX_BODY_BYTES:
            raise HTTPException(413, "size_limit")
        raw.extend(chunk)
    try:
        data = strict_json(bytes(raw))
    except InvalidReadRequest:
        raise HTTPException(422, "invalid_request") from None
    if type(data) is not dict or not _REQUIRED <= data.keys() or data.keys() - (_REQUIRED | _OPTIONAL):
        raise HTTPException(422, "invalid_request")
    title = data["title"]
    content = data.get("content", "")
    if type(title) is not str or not title.strip() or type(content) is not str:
        raise HTTPException(422, "invalid_request")
    if "source" in data and not _is_source_url(data["source"]):
        raise HTTPException(422, "invalid_request")
    if not content.strip():
        if "source" not in data:
            raise HTTPException(422, "invalid_request")
        content = data["source"]
    scope = WriteScope(SpaceId(data.pop("space_id")))
    data.update(content=content, state="inbox", captured_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return scope, data


def _require_capture_grant(request, settings):
    access = named_session_access(request.cookies.get(UI_SESSION_COOKIE_NAME), settings)
    if "authorization" in request.headers or access is None:
        raise HTTPException(401, "Authentication required")
    if access != "capture":
        raise HTTPException(403, "capture_grant_required")


async def quick_capture(request: Request):
    if not capture_enabled(request):
        raise HTTPException(404, "capture_disabled")
    settings = request.app.state.settings
    enforce_rate_limit(request, settings, request.app.state.rate_limiter)
    guard_named_ui_request(request, require_origin=True)
    _require_capture_grant(request, settings)
    if not is_ui_json_request(request):
        raise HTTPException(415, "invalid_request")
    try:
        scope, data = await _request_data(request)
        _require_capture_grant(request, request.app.state.settings)
        operations = request.app.state.space_operations
        envelope = await run_in_threadpool(operations.scoped_capture, scope, data)
    except SpaceError as exc:
        code, status, _ = public_error(exc)
        raise HTTPException(status, code) from None
    except HTTPException:
        raise
    except Exception as exc:
        log_event(_logger, logging.ERROR, "capture_outcome_unknown", "Capture outcome unconfirmed",
                  error_type=type(exc).__name__)
        raise HTTPException(503, "commit_unknown") from None
    result = envelope.result
    if result.committed:
        return {"space_id": envelope.space_id.value, "capture_id": result.capture_id,
                "path": result.path, "index_state": result.index_state}
    category = result.category if result.category in _FAILURES else "commit_unknown"
    raise HTTPException(_FAILURES[category], category)
