"""Line recognition shared by indexing and bounded section writes."""

import re

FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})(.*)$")


def parse_atx_heading(line: str) -> tuple[int, str] | None:
    match = re.match(r"^[ \t]{0,3}(#{1,6})(?:[ \t]+(.*)|[ \t]*)$", line.rstrip("\r\n"))
    if not match:
        return None
    label = re.sub(r"[ \t]+#+[ \t]*$", "", match.group(2) or "").strip()
    return len(match.group(1)), label


def track_fence(fence: str | None, marker: str, suffix: str) -> str | None:
    if fence is None:
        return marker
    if fence[0] == marker[0] and len(marker) >= len(fence) and not suffix.strip():
        return None
    return fence
