"""MCP wire contract for the explicitly selected section write."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.knowledge_spaces import SpaceError, WriteScope
from app.space_read_transport import SCOPE_FIELDS, selection

ContentHash = Annotated[str, Field(min_length=64, max_length=64, pattern=r"^[a-f0-9]{64}$")]
SECTION_PATH_MAX_BYTES = 1024


class SectionUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    path: Annotated[str, Field(min_length=1, max_length=700)]
    heading: Annotated[str, Field(min_length=1, pattern=r"^[^\r\n]+$")]
    heading_level: Annotated[int, Field(ge=1, le=6)]
    replacement_markdown: Annotated[str, Field(min_length=1, max_length=800_000)]
    expected_content_sha256: ContentHash


class SectionUpdateOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    status: Literal["updated", "unchanged"]
    content_sha256: ContentHash


def execute_section_update(operations, data, *, named, cancel=None):
    scope = None
    if SCOPE_FIELDS & data.keys():
        if not named:
            raise SpaceError("invalid_scope")
        scope = WriteScope(selection("update_section", data))
    try:
        request = SectionUpdateRequest.model_validate({key: value for key, value in data.items() if key != "space"})
        for value in (request.path, request.heading, request.replacement_markdown):
            value.encode("utf-8")
        if len(request.path.encode("utf-8")) > SECTION_PATH_MAX_BYTES:
            raise ValueError()
        if not request.heading.strip() or "\0" in request.heading:
            raise ValueError()
    except ValueError:
        raise SpaceError("validation_error") from None
    updated = operations.update_note_section(scope, request.model_dump(), cancel=cancel)
    if scope is not None:
        return {"space_id": updated.space_id.value,
                "result": SectionUpdateOutput.model_validate(updated.result, from_attributes=True).model_dump()}
    return SectionUpdateOutput.model_validate(updated, from_attributes=True).model_dump()
