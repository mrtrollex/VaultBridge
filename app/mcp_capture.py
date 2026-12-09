"""MCP request and outcome mapping for the existing scoped capture operation."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.services.capture import CAPTURE_ID_PATTERN, CaptureValidationError, capture_content, capture_text_metadata
from app.services.knowledge_spaces import SpaceError, SpaceId, WriteScope
from app.space_read_transport import InvalidReadRequest
from app.space_write_transport import is_capture_source_url


class CaptureRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    space: str = Field(description="One explicit Knowledge Space ID")
    capture_id: str = Field(min_length=36, max_length=36, pattern=CAPTURE_ID_PATTERN)
    title: str = Field(description="Nonblank title, at most 256 UTF-8 bytes")
    content: str = Field(description="Nonblank Markdown, at most 65,536 UTF-8 bytes")
    source: str = Field(default_factory=str, description="HTTP(S) attribution URL, at most 2,048 UTF-8 bytes")
    tags: list[Annotated[str, Field(description="At most 1,024 UTF-8 bytes")]] = Field(
        default_factory=list, json_schema_extra={"maxItems": 16},
    )


class CaptureOutput(BaseModel):
    capture_id: str
    path: str
    status: Literal["created", "already_applied"]
    index_state: Literal["index_pending", "index_unavailable"]


class CaptureToolError(ToolError):
    def __init__(self, category):
        super().__init__(f"{category}: Operation failed.")


class CaptureCommitUnknown(CaptureToolError):
    def __init__(self, scope, capture_id):
        super().__init__("commit_unknown")
        self.identity = {
            "space_id": scope.space_id.value,
            "capture_id": capture_id,
            "path": f"Inbox/Captures/{capture_id}.md",
        }


def execute_capture(operations, arguments, *, cancel):
    try:
        data = CaptureRequest.model_validate(arguments).model_dump(exclude_unset=True)
    except ValidationError:
        raise InvalidReadRequest() from None
    scope = WriteScope(SpaceId(data.pop("space")))
    try:
        capture_content(data["content"])
        capture_text_metadata(data)
    except CaptureValidationError as exc:
        raise CaptureToolError(exc.category) from None
    if not data["title"].strip() or ("source" in data and not is_capture_source_url(data["source"])):
        raise InvalidReadRequest()

    data.update(state="inbox", captured_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    try:
        envelope = operations.scoped_capture(scope, data, cancel=cancel)
    except SpaceError:
        raise
    except Exception:
        raise CaptureCommitUnknown(scope, data["capture_id"]) from None
    result = envelope.result
    if result.committed:
        return {"space_id": envelope.space_id.value, "result": {
            "capture_id": result.capture_id, "path": result.path,
            "status": result.category, "index_state": result.index_state,
        }}
    if result.category in {"invalid_request", "size_limit", "conflict", "unsafe_destination", "write_unavailable"}:
        raise CaptureToolError(result.category)
    raise CaptureCommitUnknown(scope, data["capture_id"])
