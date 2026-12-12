import os

import pytest
from watchdog.events import FileCreatedEvent, FileDeletedEvent, FileModifiedEvent, FileMovedEvent

from app.services.filesystem_watcher import (
    FilesystemEventInterpreter,
)
from app.services.vault import VaultService


def make_interpreter(tmp_path):
    vault_root = tmp_path / "vault"
    vault_root.mkdir()
    vault_service = VaultService(vault_root=vault_root, max_note_bytes=1_000_000)
    return (
        vault_root,
        FilesystemEventInterpreter(
            vault_service,
            semantic_data_path=vault_root / ".obsidian-chatgpt-data",
        ),
    )


@pytest.mark.parametrize("event_class", [FileCreatedEvent, FileModifiedEvent])
def test_created_and_modified_markdown_are_interpreted(tmp_path, event_class):
    vault_root, interpreter = make_interpreter(tmp_path)
    note = vault_root / "Folder" / "Note.md"
    note.parent.mkdir()
    note.write_text("Body", encoding="utf-8")

    assert interpreter.paths_for_event(event_class(str(note))) == ("Folder/Note.md",)


def test_deleted_markdown_is_interpreted_after_file_disappears(tmp_path):
    vault_root, interpreter = make_interpreter(tmp_path)

    assert interpreter.paths_for_event(FileDeletedEvent(str(vault_root / "Gone.md"))) == (
        "Gone.md",
    )


def test_rename_keeps_old_and_new_markdown_paths(tmp_path):
    vault_root, interpreter = make_interpreter(tmp_path)
    old_path = vault_root / "Old.md"
    new_path = vault_root / "New.md"
    new_path.write_text("New body", encoding="utf-8")

    assert interpreter.paths_for_event(FileMovedEvent(str(old_path), str(new_path))) == (
        "Old.md",
        "New.md",
    )


def test_non_markdown_internal_semantic_data_and_temp_paths_are_ignored(tmp_path):
    vault_root, interpreter = make_interpreter(tmp_path)
    paths = [
        vault_root / "note.txt",
        vault_root / ".obsidian" / "internal.md",
        vault_root / ".obsidian-chatgpt-data" / "derived.md",
        vault_root / ".#draft.md",
        vault_root / "~$draft.md",
    ]

    assert all(interpreter.paths_for_event(FileCreatedEvent(str(path))) == () for path in paths)


def test_outside_and_external_symlink_events_are_rejected(tmp_path):
    vault_root, interpreter = make_interpreter(tmp_path)
    outside = tmp_path / "outside.md"
    outside.write_text("External", encoding="utf-8")

    assert interpreter.paths_for_event(FileCreatedEvent(str(outside))) == ()

    link = vault_root / "linked.md"
    try:
        os.symlink(outside, link)
    except OSError as exc:
        pytest.skip(f"symlink creation unavailable: {exc}")
    assert interpreter.paths_for_event(FileCreatedEvent(str(link))) == ()


def test_disappearing_file_race_remains_safe_targeted_work(tmp_path):
    vault_root, interpreter = make_interpreter(tmp_path)
    note = vault_root / "Race.md"
    note.write_text("Body", encoding="utf-8")
    note.unlink()

    assert interpreter.paths_for_event(FileCreatedEvent(str(note))) == ("Race.md",)
