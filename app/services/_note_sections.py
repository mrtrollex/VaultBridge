"""Byte spans for the supported top-level ATX section subset."""

import re
from dataclasses import dataclass

from app.services._markdown_headings import FENCE, parse_atx_heading, track_fence
from app.services.frontmatter import frontmatter_body_offset

_LIST_MARKER = r"(?:[-+*]|[0-9]{1,9}[.)])"
_LIST = re.compile(rf"{_LIST_MARKER}(?:[ \t]+|\Z)")
_CONTAINERS = re.compile(rf"(?:>[ \t]*|{_LIST_MARKER}[ \t]+)*")
_SETEXT = re.compile(r"(?:=+|-+)[ \t]*\Z")
_HTML_BLOCK = re.compile(r"<(?:[A-Za-z/!?])")
_HTML_COMMENT = re.compile(r"<!--.*?-->")
BACKTICK = "`"


class InvalidNoteSection(ValueError):
    """The requested byte splice has no supported, unambiguous section."""


@dataclass(frozen=True)
class _Heading:
    start: int
    end: int
    line: bytes
    level: int
    label: str


def _headings(data: bytes, *, start: int = 0, replacement: bool = False) -> list[_Heading]:
    headings = []
    fence = None
    in_list = False
    preceding_text = False
    lines = data[start:].split(b"\n")
    for index, chunk in enumerate(lines):
        raw = chunk + b"\n" if index < len(lines) - 1 else chunk
        line = raw.removesuffix(b"\n").removesuffix(b"\r").decode("utf-8")
        stripped = line.lstrip(" \t")
        marker = FENCE.match(line)
        if marker:
            ticks, suffix = marker.groups()
            if "\t" in line[:len(line) - len(stripped)] or (
                fence is None and (ticks.startswith(BACKTICK) and BACKTICK in suffix
                                   or in_list and line != stripped)
            ) or (
                fence is not None and not suffix.strip() and suffix.strip(" \t")
            ):
                raise InvalidNoteSection()
            fence = track_fence(fence, ticks, suffix)
            if line == stripped:
                in_list = False
            preceding_text = False
        elif fence is None and stripped:
            heading = parse_atx_heading(line)
            probe = stripped[_CONTAINERS.match(stripped).end():]
            # Container fences can change whether following lines are Markdown.
            # Reject those rather than treating a nested fence as a top-level one.
            without_comments = _HTML_COMMENT.sub("", probe)
            if FENCE.match(probe) or "<!--" in without_comments or "-->" in without_comments or probe.count("%%") % 2:
                raise InvalidNoteSection()
            if (_HTML_BLOCK.match(probe) and without_comments.strip()
                    or _SETEXT.fullmatch(probe) and preceding_text):
                raise InvalidNoteSection()
            if heading is not None:
                if replacement or (line != stripped and in_list) or "\t" in line[:len(line) - len(stripped)]:
                    raise InvalidNoteSection()
                headings.append(_Heading(start, start + len(raw), raw, *heading))
            elif parse_atx_heading(probe) is not None and (replacement or probe == stripped):
                raise InvalidNoteSection()
            if _LIST.match(stripped):
                in_list = True
            elif line == stripped and (heading is not None or not preceding_text):
                in_list = False
            preceding_text = heading is None
        elif fence is None:
            preceding_text = False
        start += len(raw)
    if fence is not None:
        raise InvalidNoteSection()
    return headings


def replace_section(data: bytes, heading: str, heading_level: int, replacement_markdown: str) -> bytes:
    text = data.decode("utf-8")
    body = frontmatter_body_offset(text)
    replacement = replacement_markdown.encode("utf-8").replace(b"\r\n", b"\n")
    if (body is None or b"\r" in data.replace(b"\r\n", b"") or b"\r" in replacement
            or "\0" in text or "\0" in replacement_markdown or not replacement_markdown.strip()):
        raise InvalidNoteSection()
    offset = len(text[:body].encode("utf-8"))
    headings = _headings(data, start=offset)
    matches = [index for index, row in enumerate(headings) if (row.level, row.label) == (heading_level, heading)]
    if len(matches) != 1:
        raise InvalidNoteSection()
    index = matches[0]
    target = headings[index]
    if not target.line.endswith(b"\n"):
        raise InvalidNoteSection()
    end = headings[index + 1].start if index + 1 < len(headings) else len(data)
    newline = b"\r\n" if target.line.endswith(b"\r\n") else b"\n"
    span = data[target.start:end]
    if (newline == b"\r\n" and b"\n" in span.replace(b"\r\n", b"")
            or newline == b"\n" and b"\r" in span):
        raise InvalidNoteSection()
    _headings(replacement, replacement=True)
    if end < len(data) or data.endswith(b"\n"):
        if not replacement.endswith(b"\n"):
            replacement += b"\n"
    else:
        replacement = replacement.rstrip(b"\n")
    candidate = data[:target.end] + replacement.replace(b"\n", newline) + data[end:]
    if [row.line for row in _headings(candidate, start=offset)] != [row.line for row in headings]:
        raise InvalidNoteSection()
    return candidate
