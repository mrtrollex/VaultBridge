from __future__ import annotations

import logging
import os
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

from watchdog.events import FileSystemEvent, FileSystemEventHandler, FileSystemMovedEvent

from app.services.vault import SEMANTIC_EXCLUDED_DIRECTORIES, VaultService

logger = logging.getLogger("vaultbridge.filesystem_watcher")

_OBSERVER_JOIN_TIMEOUT_SECONDS = 5.0
_TEMPORARY_NAME_PREFIXES = (".#", ".~", "~$")


class _Observer(Protocol):
    def schedule(
        self,
        event_handler: FileSystemEventHandler,
        path: str,
        *,
        recursive: bool,
    ) -> Any: ...

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def join(self, timeout: float | None = None) -> None: ...

    def is_alive(self) -> bool: ...

    def unschedule_all(self) -> None: ...


class FilesystemEventInterpreter:
    """Translate watchdog events into safe vault-relative Markdown paths."""

    def __init__(self, vault_service: VaultService, *, semantic_data_path: Path) -> None:
        self._vault_service = vault_service
        self._vault_root = vault_service.vault_root
        self._semantic_data_relative = self._contained_relative_path(semantic_data_path)

    def paths_for_event(self, event: FileSystemEvent) -> tuple[str, ...]:
        if event.is_directory:
            return ()
        if event.event_type not in {"created", "modified", "deleted", "moved"}:
            return ()

        raw_paths: tuple[str | bytes, ...]
        if isinstance(event, FileSystemMovedEvent) or event.event_type == "moved":
            destination = getattr(event, "dest_path", "")
            raw_paths = (event.src_path, destination)
        else:
            raw_paths = (event.src_path,)

        paths: dict[str, None] = {}
        for raw_path in raw_paths:
            relative_path = self._safe_markdown_path(raw_path)
            if relative_path is not None:
                paths[relative_path] = None
        return tuple(paths)

    def _contained_relative_path(self, path: Path) -> PurePosixPath | None:
        try:
            resolved_path = Path(path).expanduser().resolve(strict=False)
            relative_path = resolved_path.relative_to(self._vault_root)
        except (OSError, ValueError):
            return None
        relative = PurePosixPath(relative_path.as_posix())
        return relative if relative.parts else None

    def _safe_markdown_path(self, raw_path: str | bytes) -> str | None:
        try:
            absolute_path = Path(os.path.abspath(os.fsdecode(raw_path)))
            relative_path = absolute_path.relative_to(self._vault_root)
        except (OSError, TypeError, ValueError):
            return None

        relative = PurePosixPath(relative_path.as_posix())
        if relative.suffix.lower() != ".md":
            return None
        if any(part in SEMANTIC_EXCLUDED_DIRECTORIES for part in relative.parts):
            return None
        if self._semantic_data_relative is not None and relative.is_relative_to(
            self._semantic_data_relative
        ):
            return None
        if relative.name.startswith(_TEMPORARY_NAME_PREFIXES):
            return None

        candidate = self._vault_root / Path(relative.as_posix())
        try:
            live_or_symlink = candidate.exists() or candidate.is_symlink()
        except OSError:
            live_or_symlink = True
        if live_or_symlink:
            return self._vault_service.verify_existing_markdown_path(relative.as_posix())
        return relative.as_posix()
