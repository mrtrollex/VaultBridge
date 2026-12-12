"""Administrator adapter for the existing scoped capture owner."""

from datetime import UTC, datetime

from fastapi import HTTPException

from app.services.knowledge_spaces import SpaceId, WriteScope
from app.space_write_transport import is_capture_source_url

# Allows even escaped JSON for the domain's bounded UTF-8 fields.
_MAX_BODY_BYTES = 512 * 1024
_REQUIRED = {"space_id", "capture_id", "title"}
_OPTIONAL = {"content", "source", "tags"}
_FAILURES = {"invalid_request": 422, "size_limit": 413, "conflict": 409,
             "unsafe_destination": 409, "write_unavailable": 503, "commit_unknown": 503}


def capture_request(data):
    if type(data) is not dict or not _REQUIRED <= data.keys() or data.keys() - (_REQUIRED | _OPTIONAL):
        raise HTTPException(422, "invalid_request")
    title = data["title"]
    content = data.get("content", "")
    if type(title) is not str or not title.strip() or type(content) is not str:
        raise HTTPException(422, "invalid_request")
    if "source" in data and not is_capture_source_url(data["source"]):
        raise HTTPException(422, "invalid_request")
    if not content.strip():
        if "source" not in data:
            raise HTTPException(422, "invalid_request")
        content = data["source"]
    scope = WriteScope(SpaceId(data.pop("space_id")))
    data.update(content=content, state="inbox", captured_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return scope, data


def capture_response(envelope):
    result = envelope.result
    if result.committed:
        return {"space_id": envelope.space_id.value, "capture_id": result.capture_id,
                "path": result.path, "index_state": result.index_state}
    category = result.category if result.category in _FAILURES else "commit_unknown"
    raise HTTPException(_FAILURES[category], category)
