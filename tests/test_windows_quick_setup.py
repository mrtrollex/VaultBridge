"""Quick Setup regression checks. Network provisioning is exercised separately on Windows."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tomllib
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import mcp
import pytest

from app.core.storage_identity import StorageUnavailableError, confirm_directory
from app.mcp_server import create_mcp_server
from app.services.knowledge_spaces import Capability, SpaceError, SpaceId, WriteScope
from app.services.space_runtime import compose_space_runtime
from app.services.workspace_settings import bootstrap_settings, select_configuration
from scripts.windows import build_installer
from scripts.windows import quick_setup as setup
from tests.test_space_runtime import backend as backend


@pytest.fixture
def folders(tmp_path):
    home = tmp_path / "Local č" / "VaultBridge"
    vault = tmp_path / "Test Ž"
    home.mkdir(parents=True)
    vault.mkdir()
    (vault / "Café.md").write_bytes(b"synthetic private note\n")
    return home, vault


def snapshot(vault):
    return {path.relative_to(vault): (path.read_bytes() if path.is_file() else None, path.stat().st_mtime_ns)
            for path in (vault, *vault.rglob("*"))}


def test_installer_stages_only_the_runtime_and_setup(tmp_path):
    build_installer.stage(tmp_path)
    payload = tmp_path / "payload"
    fixed = {"scripts/windows/setup.ps1", "scripts/windows/quick_setup.py", "scripts/windows/connect_client.py",
             "scripts/windows/desktop_pipe.py", "scripts/windows/desktop.py", "scripts/windows/tray.py",
             "requirements.txt", "LICENSE", "docs/WINDOWS.md"}
    files = {path.relative_to(payload).as_posix() for path in payload.rglob("*") if path.is_file()}
    icon = "scripts/windows/VaultBridge.ico"
    assert (payload / icon).read_bytes() == (tmp_path / "VaultBridge.ico").read_bytes()
    files.remove(icon)
    assert fixed | {"app/mcp_server.py", "app/core/storage_identity.py"} <= files
    for name in files - fixed:
        assert name.startswith("app/") and name.endswith(".py")
    for name in files:
        assert (payload / name).read_bytes() == (build_installer.ROOT / name).read_bytes()


def test_effective_named_profile_ignores_inherited_configuration(folders, tmp_path):
    home, vault = folders
    before = snapshot(vault)
    setup.save_confirmation(home, confirm_directory(vault, mounted=False))
    with patch.dict(os.environ, {
        "APP_STATE_PATH": str(tmp_path / "production"), "APP_STATE_GUARD_PATH": str(tmp_path / "guard"),
        "API_KEY": "synthetic", "API_KEY_PREVIOUS": "synthetic-old", "MCP_WRITE_ENABLED": "true",
        "MCP_HTTP_ENABLED": "true", "SEMANTIC_WATCH_ENABLED": "true", "KNOWLEDGE_SPACES_JSON": "invalid",
        "STORAGE_IDENTITY_FILE": str(vault / "wrong"), "VAULT_PATH": str(tmp_path),
    }):
        setup.configure(home)
        settings = select_configuration(bootstrap_settings())
        assert settings.app_state_path is settings.app_state_guard_path is None
        assert not settings.api_key.get_secret_value() and not settings.previous_api_key.get_secret_value()
        assert not (settings.mcp_http_enabled or settings.mcp_write_enabled or settings.semantic_watch_enabled)
        runtime = create_mcp_server()._vaultbridge_runtime
        runtime.start()
        try:
            assert runtime.resource is runtime.scheduler is runtime.watcher is None
            space, = runtime.operations.readable_spaces()
            assert space["space_id"] == "default" and space["indexing"] == "disabled"
            assert {"read_note", "literal_search"} <= set(space["read_capabilities"])
            assert runtime.operations.selected_space_status()[0]["index_state"] == "disabled"
            scope = WriteScope(SpaceId("default"))
            for operation in (Capability.CREATE_NOTE, Capability.APPEND_NOTE,
                              Capability.UPDATE_NOTE_SECTION, Capability.CAPTURE):
                with pytest.raises(SpaceError, match="unknown_or_denied_space"):
                    runtime.resolver.authorize_write(scope, operation)
            with pytest.raises(SpaceError, match="indexing_disabled"):
                runtime.resolver.authorize_index(scope)
        finally:
            runtime.shutdown()
        assert runtime._state == "stopped"
    assert not (home / "state").exists()
    assert not (tmp_path / "production").exists() and not (tmp_path / "guard").exists()
    assert snapshot(vault) == before


def test_missing_unavailable_and_substituted_storage_fail_closed(folders):
    home, vault = folders
    with pytest.raises(ValueError):
        setup.configure(home)
    setup.save_confirmation(home, confirm_directory(vault, mounted=False))
    original = vault.with_name("original")
    vault.rename(original)
    with pytest.raises(StorageUnavailableError):
        setup.configure(home)
    vault.mkdir()
    with pytest.raises(StorageUnavailableError):
        setup.configure(home)
    assert not list(vault.iterdir())


def test_semantic_setup_requires_desktop_and_discloses_cost_before_approval(folders, monkeypatch):
    home, vault = folders
    (home / "uv.exe").touch()
    monkeypatch.setattr(sys, "path", sys.path.copy())
    with pytest.raises(ValueError):
        setup.install(home, vault, wizard=True, semantic=True)

    def decline(prompt):
        assert str(vault) in prompt and "cannot create" in prompt and "hosted AI provider" in prompt
        assert all(text in prompt for text in ("internet", "locally", "outside", "CPU", "disk", "readiness"))
        return False

    monkeypatch.setattr(setup, "ask_in_window", decline)
    assert setup.install(home, vault, wizard=True, desktop=True, semantic=True) == 1
    assert list(home.iterdir()) == [home / "uv.exe"]


def test_semantic_profile_requires_matching_persisted_root(folders, backend):
    home, vault = folders
    before = snapshot(vault)
    data = home / "desktop"
    cache = data / "models"
    cache.mkdir(parents=True)
    receipts = [confirm_directory(path, mounted=False) for path in (data, vault, cache)]
    setup.save_confirmation(home, receipts[1])
    (home / "desktop.json").write_text(json.dumps({"version": 1, "directories": receipts}), encoding="utf-8")
    with patch.dict(os.environ, {"HF_HOME": str(vault), "HF_ENDPOINT": "invalid", "HF_TOKEN": "synthetic",
                                 "SEMANTIC_MODEL": "unexpected", "MCP_WRITE_ENABLED": "true"}):
        setup.configure(home, semantic=True)
        settings = bootstrap_settings()
        assert os.environ["HF_HOME"] == str(cache) and os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] == "1"
        assert "HF_TOKEN" not in os.environ and "HF_ENDPOINT" not in os.environ
        assert settings.semantic_watch_enabled and not settings.mcp_write_enabled
        assert settings.semantic_model != "unexpected" and settings.semantic_data_path == data
        with compose_space_runtime(settings, verify_storage=True, desktop_index=True) as runtime:
            runtime.scheduler.wait(10)
            assert runtime.operations.selected_space_status()[0]["search_available"]
            assert len(runtime.operations.scoped_semantic_search("private").items) == 1
        (model, directory), = backend.instances
        assert model == settings.semantic_model and directory.samefile(cache)
        database = data / "semantic-index.sqlite3"
        db = sqlite3.connect(database)
        try:
            assert db.execute("SELECT value FROM meta WHERE key='knowledge_space_id'").fetchone() == ("default",)
            db.execute("UPDATE meta SET value=? WHERE key='knowledge_space_root_sha256'", ("0" * 64,))
            db.commit()
        finally:
            db.close()
        foreign = database.read_bytes()
        with compose_space_runtime(settings, verify_storage=True, desktop_index=True) as runtime:
            runtime.scheduler.wait(10)
            assert not runtime.operations.selected_space_status()[0]["search_available"]
            assert runtime.operations.scoped_literal_search("private").items
        assert database.read_bytes() == foreign and len(backend.instances) == 1
    assert snapshot(vault) == before


@pytest.mark.parametrize("stage", ["cancel", "replaced", "dependencies", "configuration", "check"])
@pytest.mark.parametrize("wizard", [False, True])
def test_failed_install_never_publishes_client(folders, monkeypatch, capsys, stage, wizard):
    home, vault = folders
    (home / "uv.exe").touch()
    monkeypatch.setattr(sys, "path", sys.path.copy())

    def consent(prompt):
        if wizard:
            identity = confirm_directory(vault, mounted=False)["identity"]
            assert str(vault) in prompt and all(str(value) in prompt for value in identity[1:])
            assert "cannot create" in prompt and "hosted AI provider" in prompt
        if stage == "replaced":
            vault.rename(vault.with_name("original"))
            vault.mkdir()
        if wizard:
            return stage != "cancel"
        return "no" if stage == "cancel" else "READ ONLY"

    def dependencies(*args, **kwargs):
        assert stage not in ("cancel", "replaced")
        if stage == "dependencies":
            raise subprocess.CalledProcessError(1, "uv")
        if stage == "configuration":
            (home / "config").mkdir()
            (home / "config/storage.json").write_bytes(b"preserve")

    def fail(_home, *, installing):
        assert installing
        assert stage == "check"
        raise TimeoutError

    if wizard:
        monkeypatch.setattr(sys, "executable", str(home / "runtime/private/python.exe"))
        monkeypatch.setattr(sys, "argv", ["quick_setup.py", "--setup-wizard", str(vault)])
        monkeypatch.setattr("builtins.input", lambda _: pytest.fail("hidden console prompt"))
        monkeypatch.setattr(setup, "ask_in_window", consent)
    else:
        monkeypatch.setattr("builtins.input", consent)

    def run():
        return setup.main() if wizard else setup.install(home, vault)

    monkeypatch.setattr(subprocess, "run", dependencies)
    monkeypatch.setattr(setup, "check", fail)
    if stage == "cancel":
        assert run() != 0
    else:
        errors = {"replaced": StorageUnavailableError, "dependencies": subprocess.CalledProcessError,
                  "configuration": FileExistsError, "check": TimeoutError}
        with pytest.raises(errors[stage]):
            run()
    if wizard:
        expected = {"cancel": ["VB cancelled"], "replaced": [], "dependencies": ["VB packages"],
                    "configuration": ["VB packages"], "check": ["VB packages", "VB check"]}
        assert capsys.readouterr().out.splitlines() == ["VB storage", *expected[stage]]
    assert not (home / "client.toml").exists()
    if stage == "configuration":
        assert (home / "config/storage.json").read_bytes() == b"preserve"
    elif stage != "check":
        assert not (home / "config").exists()


def install_offline(home, vault, monkeypatch):
    (home / "uv.exe").touch()
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr("builtins.input", lambda _: "READ ONLY")

    def offline_packages(*args, **kwargs):
        # Reuse the test environment's installed wheels in this network-free subprocess test.
        packages = home / "packages"
        packages.mkdir()
        dependencies = Path(mcp.__file__).parents[1]
        (packages / "test.pth").write_text(f"import site; site.addsitedir({ascii(str(dependencies))})\n",
                                           encoding="ascii")

    with patch.object(subprocess, "run", offline_packages):
        assert setup.install(home, vault) == 0


def test_nested_journal_install_and_recheck(tmp_path, monkeypatch, capfd):
    home, vault = tmp_path / "VaultBridge", tmp_path / "Notes"
    home.mkdir()
    for offset in range(730):
        day = date(2023, 1, 1) + timedelta(days=offset)
        path = vault / day.strftime("Journal/%Y/%m/%Y-%m-%d.md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"synthetic journal entry\n")
    before = snapshot(vault)
    install_offline(home, vault, monkeypatch)
    assert (home / "client.toml").is_file()
    assert capfd.readouterr().out.count("clean shutdown") == 2
    assert snapshot(vault) == before

    result = subprocess.run([*setup.command(home), "--check"], cwd=home, capture_output=True, timeout=90)
    assert result.returncode == 0 and result.stdout.count(b"clean shutdown") == 2
    assert snapshot(vault) == before


def test_install_rejects_replaced_storage_after_tool_discovery(folders, monkeypatch):
    home, vault = folders
    original = vault.with_name("original")
    new_id = setup.uuid4

    def replace_before_lookup():
        # Generate the probe name only after the selected server has initialized.
        vault.rename(original)
        vault.mkdir()
        return new_id()

    monkeypatch.setattr(setup, "uuid4", replace_before_lookup)
    with pytest.raises(ValueError, match="Quick Setup check failed"):
        install_offline(home, vault, monkeypatch)
    assert original.is_dir() and not list(vault.iterdir())
    assert not (home / "client.toml").exists()


def test_installed_protocol_check_and_removal(folders, monkeypatch, capfd):
    home, vault = folders
    before = snapshot(vault)
    install_offline(home, vault, monkeypatch)
    out, err = capfd.readouterr()
    assert out.count("clean shutdown") == 2 and "synthetic private" not in out + err
    assert "Café.md" not in out + err
    assert not (home / "state").exists()
    assert not (home / "uv.exe").exists() and not (home / ".env").exists()
    config = tomllib.loads((home / "client.toml").read_text(encoding="utf-8"))["mcp_servers"]["vaultbridge_local"]
    assert Path(config["cwd"]) == home
    assert [config["command"], *config["args"]] == setup.command(home)
    assert Path(config["args"][-1]).parent == home
    for required in (home / "client.toml", home / "config/storage.json"):
        missing = required.with_suffix(".missing")
        required.rename(missing)
        result = subprocess.run([config["command"], *config["args"]], cwd=config["cwd"],
                                input=b"", capture_output=True, timeout=30)
        assert result.returncode != 0 and not result.stdout
        assert str(vault).encode() not in result.stderr
        missing.rename(required)
    shutil.rmtree(home)
    assert snapshot(vault) == before


@pytest.mark.skipif(sys.platform != "win32", reason="native Windows PowerShell and junction handling")
@pytest.mark.parametrize("wizard", [False, True])
def test_bootstrap_refuses_invalid_or_occupied_paths(folders, tmp_path, wizard):
    home, vault = folders
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = Path(setup.__file__).with_name("setup.ps1")
    env = {"LOCALAPPDATA": str(home.parent), "PATH": str(ps.parent),
           **{key: os.environ[key] for key in ("SystemRoot", "PROCESSOR_ARCHITECTURE", "TEMP", "TMP")}}
    (home / "unrelated").write_bytes(b"preserve")
    before = snapshot(home)
    junction = tmp_path / "junction"
    subprocess.run([ps, "-NoProfile", "-Command",
                    "New-Item -ItemType Junction -Path $env:LINK -Target $env:TARGET | Out-Null"],
                   env=env | {"LINK": str(junction), "TARGET": str(vault)}, check=True)
    try:
        assert junction.is_junction()
        options = ["-Wizard"] if wizard else []
        unsupported = [ps, "-NoProfile", "-NonInteractive", "-File", script, *options, "-Semantic",
                       "-VaultPath", vault]
        result = subprocess.run(unsupported, env=env, capture_output=True, input=b"", timeout=20)
        assert result.returncode and b"desktop profile" in (result.stdout if wizard else result.stderr)
        assert snapshot(home) == before
        for path, error in ((tmp_path / "missing", b"existing folder"), (vault / "Café.md", b"existing folder"),
                            (junction, b"existing folder"), (home.parent, b"separate"),
                            (vault, b"existing installation")):
            command = [ps, "-NoProfile", "-NonInteractive", "-File", script, *options, "-VaultPath", path]
            result = subprocess.run(command, env=env,
                                    capture_output=True, input=b"", timeout=20)
            assert result.returncode and error in (result.stdout if wizard else result.stderr)
            assert snapshot(home) == before
    finally:
        junction.rmdir()
