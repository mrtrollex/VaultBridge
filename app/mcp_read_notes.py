"""Bounded MCP projection of existing single-note reads."""

import json
from typing import Literal
from unicodedata import category

from mcp_types import CallToolResult, TextContent

from app.services.knowledge_spaces import DEFAULT_SPACE_ID, QualifiedPath, SpaceError, SpaceId
from app.services.vault import NoteNotFoundError, NoteReadBudgetExceeded, NoteTooLargeError, VaultValidationError
from app.space_read_transport import SCOPE_FIELDS, InvalidReadRequest, OneSpaceOutput, _Output, _text, selection

MAX_BATCH_NOTES = 8
MAX_PATH_BYTES = 1024
MAX_RESULT_BYTES = 512 * 1024

READ_NOTES_PARAMETERS = {
    "type": "object",
    "properties": {
        "paths": {
            "type": "array", "minItems": 1, "maxItems": MAX_BATCH_NOTES, "uniqueItems": True,
            "items": {"type": "string", "minLength": 1, "maxLength": MAX_PATH_BYTES,
                      "description": "Canonical vault-relative Markdown path, up to 1024 UTF-8 bytes."},
        },
        "space": {"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,63}$",
                  "description": "One Knowledge Space. Omission selects default."},
    },
    "required": ["paths"],
    "additionalProperties": False,
}


class ReadNoteItem(_Output):
    status: Literal["ok"]
    path: str
    content: str


class UnavailableNoteItem(_Output):
    status: Literal["note_unavailable", "size_limit"]


class ReadNotesItems(_Output):
    notes: list[ReadNoteItem | UnavailableNoteItem]


ReadNotesOutput = OneSpaceOutput[ReadNotesItems]


def _arguments(data):
    if SCOPE_FIELDS & data.keys():
        space = selection("read", data)
    else:
        space = DEFAULT_SPACE_ID
    paths = data.get("paths")
    if data.keys() - {"paths", "space"} or type(paths) is not list or not 1 <= len(paths) <= MAX_BATCH_NOTES:
        raise InvalidReadRequest()
    seen = set()
    for path in paths:
        _text(path, MAX_PATH_BYTES)
        if (path != path.strip() or not path.lower().endswith(".md") or "\\" in path or ":" in path
                or any(part in {"", ".", ".."} for part in path.split("/"))
                or any(category(character) == "Cc" for character in path) or path in seen):
            raise InvalidReadRequest()
        seen.add(path)
    return space, paths


def _compact(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _result(space: SpaceId, notes: list[dict]) -> CallToolResult:
    payload = {"space_id": space.value, "result": {"notes": notes}}
    result = CallToolResult(
        structured_content=payload, content=[TextContent(type="text", text=_compact(payload))],
    )
    # Match the SDK runner's aliased result fields, including protocol defaults.
    # ASCII escaping bounds the compact UTF-8 transport serialization as well.
    if len(_compact(result.model_dump(mode="json", by_alias=True, exclude_none=True))) > MAX_RESULT_BYTES:
        raise SpaceError("size_limit")
    return result


def execute_read_notes(operations, data, *, cancel):
    space, paths = _arguments(data)
    notes = []
    for path in paths:
        cancel.check()
        try:
            # Each copy of normalized content takes at least its UTF-8 length in
            # the ASCII result. CRLF normalization can at most halve source bytes.
            # A source larger than the whole result budget therefore cannot fit.
            note = operations.read_note(QualifiedPath(space, path), cancel=cancel, max_source_bytes=MAX_RESULT_BYTES)
        except NoteReadBudgetExceeded:
            raise SpaceError("size_limit") from None
        except NoteTooLargeError:
            row = {"status": "size_limit"}
        except (NoteNotFoundError, VaultValidationError):
            row = {"status": "note_unavailable"}
        else:
            canonical = note.identity.canonical_relative_path
            row = ({"status": "ok", "path": canonical, "content": note.note.content}
                   if canonical == path else {"status": "note_unavailable"})
        notes.append(row)
        result = _result(space, notes)
    cancel.check()
    return result
