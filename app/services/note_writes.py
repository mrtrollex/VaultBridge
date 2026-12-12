from __future__ import annotations


def clean_note_title(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("title cannot be empty")
    return value


def clean_note_tags(values: list[str]) -> list[str]:
    cleaned: list[str] = []
    for tag in values:
        tag = tag.strip().lstrip("#")
        if tag and tag not in cleaned:
            cleaned.append(tag[:80])
    return cleaned
