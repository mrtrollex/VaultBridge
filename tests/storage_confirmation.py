"""Prepare the same out-of-vault confirmation file as an operator of a disposable vault."""

import json
from pathlib import Path

from app.core.storage_identity import confirm_directory


def confirmed_storage(path: Path, *directories: Path) -> Path:
    path.write_text(json.dumps({
        "version": 1,
        "directories": [confirm_directory(directory, mounted=False) for directory in directories],
    }), encoding="utf-8")
    return path


def confirmed_settings(settings, path: Path):
    if settings.knowledge_spaces_json is not None:
        spaces = json.loads(settings.knowledge_spaces_json)["spaces"]
        directories = [Path(space["root"]) for space in spaces]
        data_directories = [Path(space["semantic_data_path"]) for space in spaces if space["indexing"] == "enabled"]
    else:
        directories = [settings.vault_path]
        data_directories = [settings.semantic_data_path]
    for data in data_directories:
        data.mkdir(parents=True, exist_ok=True)
    return settings.model_copy(update={
        "storage_identity_file": confirmed_storage(path, *directories, *data_directories),
    })
