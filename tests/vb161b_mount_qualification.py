"""Exercise a real Linux bind mount in a private mount namespace."""

import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.storage_identity import StorageUnavailableError, confirm_directory, verify_directory
from app.main import create_app
from app.services.knowledge_spaces import Capability, Dialect, SpaceError
from tests.test_space_runtime import backend


def mount(*arguments):
    subprocess.run(["mount", *arguments], check=True)


def unmount(path):
    subprocess.run(["umount", path], check=True)


def qualify(base):
    root, source, replacement, data = (base / name for name in ("workspace", "source", "other", "index"))
    for path in (root, source, replacement, data):
        path.mkdir()
    nested, alias = source / "nested", base / "alias"
    nested.mkdir()
    alias.mkdir()
    (root / "Note.md").write_text("# Placeholder", encoding="utf-8")
    (source / "Note.md").write_text("# Verified mounted source", encoding="utf-8")
    (replacement / "Note.md").write_text("# Unintended storage", encoding="utf-8")
    mount("--bind", source, root)
    try:
        mount("-o", "remount,bind,ro", root)
        receipt = confirm_directory(root, mounted=True)
        assert receipt["identity"][0] == "linux-filesystem"
        assert os.statvfs(root).f_flag & os.ST_RDONLY
        configured = base / "storage.json"
        configured.write_text(json.dumps({
            "version": 1, "directories": [receipt, confirm_directory(data, mounted=False)],
        }), encoding="utf-8")
        properties = dict(space_id="default", root=str(root), semantic_data_path=str(data), read="allow",
                          write="deny", indexing="enabled", dialects=[item.value for item in Dialect],
                          capabilities=[item.value for item in Capability])
        settings = Settings(vault_path=root, semantic_data_path=data, storage_identity_file=configured,
                            knowledge_spaces_json=json.dumps({"version": 1, "spaces": [properties]}),
                            api_key="fixture-key", semantic_model="e6-test")
        with pytest.MonkeyPatch.context() as patch:
            backend.__wrapped__(patch)
            app = create_app(settings=settings)
            with TestClient(app) as client:
                app.state.space_runtime.scheduler.wait(timeout=15)
                headers = {"Authorization": "Bearer fixture-key"}
                assert client.get("/health/ready").status_code == 200
                assert client.get("/notes/read", headers=headers, params={"path": "Note.md"}).json()["content"] == (
                    "# Verified mounted source"
                )
                assert client.post("/notes", headers=headers, json={"title": "Denied"}).status_code == 403
                unmount(root)
                try:
                    assert client.get("/health/live").status_code == 200
                    assert client.get("/health/ready").status_code == 503
                    assert client.get("/notes/read", headers=headers, params={"path": "Note.md"}).status_code == 503
                finally:
                    mount("--bind", source, root)
                    mount("-o", "remount,bind,ro", root)
                verify_directory(root, receipt)
                assert client.get("/health/ready").status_code == 200
        mount("--bind", nested, alias)
        try:
            confirmation = json.loads(configured.read_text(encoding="utf-8"))
            confirmation["directories"].append(confirm_directory(alias, mounted=True))
            configured.write_text(json.dumps(confirmation), encoding="utf-8")
            aliased = properties | {"space_id": "overlap", "root": str(alias), "indexing": "disabled",
                                    "semantic_data_path": str(base / "other-index")}
            overlap = Settings(**settings.model_dump(), storage_identity_file=configured,
                               knowledge_spaces_json=json.dumps({"version": 1, "spaces": [properties, aliased]}))
            with pytest.raises(SpaceError, match="invalid_configuration"):
                create_app(settings=overlap)
        finally:
            unmount(alias)
    finally:
        unmount(root)
    with pytest.raises(StorageUnavailableError):
        verify_directory(root, receipt)
    mount("--bind", replacement, root)
    try:
        with pytest.raises(StorageUnavailableError):
            verify_directory(root, receipt)
    finally:
        unmount(root)
    return {"read_only_bind_ready_with_separate_index": True, "live_after_unmount": True,
            "same_storage_remount_verified": True, "placeholder_and_replacement_refused": True,
            "overlapping_bind_alias_refused": True}


if __name__ == "__main__":
    with TemporaryDirectory(prefix="vb161b-native-mount-", dir=Path.home()) as fixture:
        print(json.dumps(qualify(Path(fixture)), indent=2))
