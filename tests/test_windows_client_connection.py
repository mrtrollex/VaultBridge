"""No client discovery or writes outside the temporary Windows profile."""

import os
import sys
import tomllib
from pathlib import Path
from unittest.mock import Mock

import pytest

from app.core.storage_identity import StorageUnavailableError, confirm_directory
from scripts.windows import connect_client as client
from scripts.windows import quick_setup as setup

SETTINGS = b"""# keep this comment
model = "test"
model_provider = "example"
approval_policy = "on-request"
sandbox_mode = "read-only"
[model_providers.example]
name = "Example"
[plugins.example]
enabled = true
[permissions.isolated.filesystem]
":workspace_roots" = "read"
[mcp_servers.other]
url = "https://example.invalid"
enabled = false
[mcp_servers.other.http_headers]
Example = "synthetic-private-value" # untouched
"""


@pytest.mark.parametrize("ending", [b"\n", b"\r\n"])
@pytest.mark.parametrize("content", [SETTINGS, SETTINGS.rstrip(), b"", b"# empty"])
def test_append_only_one_entry(tmp_path, ending, content):
    text = setup.client_text(tmp_path / "Local č" / "VaultBridge")
    original = content.replace(b"\n", ending)
    proposed = client.proposed_bytes(original, text)
    expected_ending = ending if b"\n" in content else b"\n"
    assert proposed.startswith(original) and proposed.endswith(text.encode().replace(b"\n", expected_ending))
    expected = tomllib.loads(original.decode())
    expected.setdefault("mcp_servers", {}).update(tomllib.loads(text)["mcp_servers"])
    assert tomllib.loads(proposed.decode()) == expected
    assert client.proposed_bytes(proposed, text) is None


@pytest.mark.parametrize("extra", ['enabled = false', 'default_tools_approval_mode = "approve"',
                                    'env = { name = "other" }'])
def test_existing_policy_is_a_conflict(tmp_path, extra):
    text = setup.client_text(tmp_path)
    with pytest.raises(client.Conflict):
        client.proposed_bytes((text + extra).encode(), text)


@pytest.mark.parametrize("policy", [
    "", "enabled = false", 'enabled_tools = ["list_notes"]', 'disabled_tools = ["read_note"]',
    'default_tools_approval_mode = "prompt"', '[mcp_servers.personal.tools.read_note]\napproval_mode = "prompt"',
])
def test_other_name_cannot_duplicate_installed_launcher(tmp_path, policy):
    text = setup.client_text(tmp_path)
    existing = text.replace("mcp_servers.vaultbridge_local", "mcp_servers.personal")
    with pytest.raises(client.Conflict):
        client.proposed_bytes(SETTINGS + (existing + policy).encode(), text)


@pytest.mark.parametrize("script, cwd", [
    (r"c:\LOCAL Č\VaultBridge\.\quick_setup.py", r"C:\LOCAL č\VaultBridge\\"),
    ("C:/Local Č/VaultBridge/other/../quick_setup.py", None),
    (r"\Local č\VaultBridge\quick_setup.py", None),
    ("/LOCAL Č/VaultBridge/QUICK_SETUP.PY", None),
    (r"\Local č\VaultBridge\quick_setup.py", "C:/Other"),
    ("C:quick_setup.py", None),
    ("C:quick_setup.py", "C:/Local č/VaultBridge"),
    ("C:quick_setup.py", "D:/Other"),
    (r".\QUICK_SETUP.PY", "c:/local č/vaultbridge"),
    ("quick_setup.py", None),
    ("C:/Local č/VaultBridge/quick_setup.py", "D:/Other"),
    ("C:/Local č/VaultBridge/other/quick_setup.py", "C:/Local č/VaultBridge"),
])
def test_windows_launcher_spellings(script, cwd):
    text = """[mcp_servers.vaultbridge_local]
command = 'C:/Local č/VaultBridge/runtime/python.exe'
args = ['-I', '-S', '-B', '-X', 'utf8', 'C:/Local č/VaultBridge/quick_setup.py']
cwd = 'C:/Local č/VaultBridge'
startup_timeout_sec = 60
"""
    alias = rf"""[mcp_servers.personal]
command = 'c:\LOCAL Č\VaultBridge\runtime\PYTHON.EXE'
args = ['-I', '-S', '-B', '-X', 'utf8', '{script}']
enabled = false
"""
    if cwd is not None:
        alias += f"cwd = '{cwd}'\n"
    with pytest.raises(client.Conflict):
        client.proposed_bytes(alias.encode(), text)


@pytest.mark.parametrize("command, script", [
    ("python.exe", "quick_setup.py"),
    (r".\runtime\python.exe", r".\QUICK_SETUP.PY"),
    ("py", "D:/Other/quick_setup.py"),
])
def test_launcher_filename_requires_manual_review(tmp_path, command, script):
    alias = rf"""[mcp_servers.personal]
command = '{command}'
args = ['-I', '{script}', '--option']
enabled = false
disabled_tools = ['read_note']
default_tools_approval_mode = 'prompt'
"""
    with pytest.raises(client.LauncherConflict):
        client.proposed_bytes(SETTINGS + alias.encode(), setup.client_text(tmp_path))


@pytest.mark.parametrize("script", ["other.py", "other/not_quick_setup.py", "quick_setup.py.bak"])
def test_unrelated_stdio_server_keeps_its_policy(monkeypatch, script):
    # A POSIX tmp_path would be drive-less under Windows path rules.
    home = Path("C:/Local č/VaultBridge")
    monkeypatch.setattr(sys, "executable", str(home / "runtime/python.exe"))
    text = setup.client_text(home)
    other = text.replace("mcp_servers.vaultbridge_local", "mcp_servers.personal").replace("quick_setup.py", script)
    original = SETTINGS + (other + "enabled = false\n").encode()
    assert client.proposed_bytes(original, text) == original + b"\n" + text.encode()


@pytest.mark.parametrize("original", [
    b"broken = [", b"bad = '\xff'", b"\xef\xbb\xbf# bom", b"# first\r\n# second\n",
    b"mcp_servers = 1", b"mcp_servers = {}", b"[[mcp_servers]]", b"mcp_servers.other = false",
    b'[mcp_servers.other]\nurl = "a"\ncommand = "b"', b'[mcp_servers.VaultBridge_Local]\ncommand = "b"',
    b'profile = "alternate"', b'[profiles.other]', b"[mcp_servers]\n[mcp_servers]",
])
def test_unsupported_layouts_and_encoding(tmp_path, original):
    with pytest.raises(ValueError):
        client.proposed_bytes(original, setup.client_text(tmp_path))


@pytest.fixture
def windows_install(tmp_path, monkeypatch):
    profile = tmp_path / "User č"
    home = profile / "AppData/Local/VaultBridge"
    runtime = home / "runtime/cpython-3.12.13-windows-x86_64-none/python.exe"
    runtime.parent.mkdir(parents=True)
    runtime.touch()
    (home / "quick_setup.py").touch()
    vault = tmp_path / "Notes Ž"
    vault.mkdir()
    setup.save_confirmation(home, confirm_directory(vault, mounted=False))
    path = profile / ".codex/config.toml"
    path.parent.mkdir()
    path.write_bytes(SETTINGS)
    for name in ("CODEX_HOME", "WSL_DISTRO_NAME", "WSL_INTEROP", "SSH_CONNECTION"):
        monkeypatch.delenv(name, raising=False)
    for name, value in {"HOME": profile, "USERPROFILE": profile, "HOMEDRIVE": profile.drive,
                        "HOMEPATH": str(profile)[2:], "LOCALAPPDATA": home.parent}.items():
        monkeypatch.setenv(name, str(value))
    monkeypatch.setattr(sys, "executable", str(runtime))
    text = setup.client_text(home)
    (home / "client.toml").write_text(text, encoding="utf-8")
    return home, path, vault, text


@pytest.mark.skipif(sys.platform != "win32", reason="Windows user ACLs, NTFS and native dialog")
class TestNativeRegistration:
    @pytest.mark.parametrize("case", ["restricted_alias", "rooted_alias", "alternate_python", "not_indexed"])
    def test_refuse_before_prompt_or_staging(self, windows_install, monkeypatch, case):
        import win32api
        import win32con as con

        home, path, vault, text = windows_install
        manual = home / "client.toml"
        if case != "not_indexed":
            alias = text.replace("mcp_servers.vaultbridge_local", "mcp_servers.personal")
            if case == "rooted_alias":
                # Omit cwd and the script drive, keeping the installed interpreter fully qualified.
                script = (home / "quick_setup.py").as_posix()
                alias = "".join(line for line in alias.splitlines(keepends=True) if not line.startswith("cwd ="))
                alias = alias.replace(script, script.removeprefix(home.drive))
            elif case == "alternate_python":
                alias = '[mcp_servers.personal]\ncommand = "python.exe"\nargs = ["quick_setup.py"]\n'
            policy = b'enabled = false\ndisabled_tools = ["read_note"]\ndefault_tools_approval_mode = "prompt"\n'
            path.write_bytes(SETTINGS + alias.encode() + policy)
        else:
            attributes = path.stat().st_file_attributes | con.FILE_ATTRIBUTE_NOT_CONTENT_INDEXED
            win32api.SetFileAttributes(str(path), attributes)
            assert path.stat().st_file_attributes & con.FILE_ATTRIBUTE_NOT_CONTENT_INDEXED

        before = path.stat()
        original = path.read_bytes()
        dialog = Mock(return_value=con.IDYES)
        stage = Mock(side_effect=AssertionError("unexpected staging"))
        monkeypatch.setattr(win32api, "MessageBox", dialog)
        monkeypatch.setattr(client, "staged", stage)
        assert client.connect(home, text, setup.verified_vault) == client.FAILED
        stage.assert_not_called()
        dialog.assert_called_once()
        message = dialog.call_args.args[1]
        assert "Manual configuration required" in message and "synthetic-private-value" not in message
        if case != "not_indexed":
            assert "another name" in message and "personal" not in message
        after = path.stat()
        assert os.path.samestat(before, after) and before.st_mtime_ns == after.st_mtime_ns
        assert before.st_file_attributes == after.st_file_attributes
        assert path.read_bytes() == original and list(path.parent.iterdir()) == [path]
        assert manual.read_text(encoding="utf-8") == text and not list(vault.iterdir())

    def test_backup_permissions_and_repeat(self, windows_install):
        import win32security as security

        home, path, vault, text = windows_install
        owner = security.GetFileSecurity(str(path), security.OWNER_SECURITY_INFORMATION).GetSecurityDescriptorOwner()
        private = f"D:P(A;;FA;;;{security.ConvertSidToStringSid(owner)})"
        original_acl = client.security_info(path, owner)[1]
        confirm = Mock(return_value=True)
        assert client.register(home, text, setup.verified_vault, confirm) == client.REGISTERED
        confirm.assert_called_once_with(path)
        backup, = path.parent.glob("*.bak")
        assert backup.read_bytes() == SETTINGS
        assert client.security_info(backup, owner)[1] == private
        assert client.security_info(path, owner)[1] == original_acl
        assert path.read_bytes() == client.proposed_bytes(SETTINGS, text)
        saved = client.snapshot(path, owner)
        assert client.register(home, text, setup.verified_vault, confirm) == client.ALREADY
        confirm.assert_called_once()
        assert client.snapshot(path, owner) == saved
        assert set(path.parent.iterdir()) == {path, backup}
        assert not list(vault.iterdir())

    @pytest.mark.parametrize("variable", ["HOME", "HOMEPATH", "CODEX_HOME", "WSL_DISTRO_NAME", "SSH_CONNECTION",
                                           "LOCALAPPDATA", "USERPROFILE"])
    def test_ambiguous_environment(self, windows_install, monkeypatch, variable):
        home, path, _, text = windows_install
        monkeypatch.setenv(variable, str(home))
        with pytest.raises(ValueError):
            client.register(home, text, setup.verified_vault, pytest.fail)
        assert path.read_bytes() == SETTINGS

    @pytest.mark.parametrize("case", ["changed", "replaced", "cancel", "manual_changed", "storage_replaced"])
    def test_review_races_and_cancel(self, windows_install, case):
        home, path, vault, text = windows_install
        manual = home / "client.toml"

        def approve(target):
            assert target == path and list(path.parent.iterdir()) == [path]
            if case == "changed":
                path.write_bytes(SETTINGS.replace(b"test", b"next"))
            elif case == "replaced":
                new = path.with_suffix(".new")
                new.write_bytes(SETTINGS)
                os.replace(new, path)
            elif case == "manual_changed":
                manual.write_bytes(b"modified")
            elif case == "storage_replaced":
                vault.rename(vault.with_name("original"))
                vault.mkdir()
            return case != "cancel"

        if case == "cancel":
            assert client.register(home, text, setup.verified_vault, approve) == client.SKIPPED
        else:
            with pytest.raises((ValueError, StorageUnavailableError)):
                client.register(home, text, setup.verified_vault, approve)
        assert path.read_bytes() == (SETTINGS.replace(b"test", b"next") if case == "changed" else SETTINGS)
        assert list(path.parent.iterdir()) == [path]
        assert not list(vault.iterdir())

    @pytest.mark.parametrize("case", ["missing", "manual", "vault", "hardlink", "stream", "readonly", "conflict",
                                       "malformed", "shared", "project"])
    def test_unsafe_config_never_asks_or_leaks(self, windows_install, monkeypatch, case):
        import win32api
        import win32security as security

        home, path, vault, text = windows_install
        if case == "missing":
            path.unlink()
        elif case == "manual":
            (home / "client.toml").write_text(text.replace("-I", "-i"), encoding="utf-8")
        elif case == "vault":
            (home / "config/storage.json").unlink()
            (home / "config").rmdir()
            setup.save_confirmation(home, confirm_directory(path.parent, mounted=False))
        elif case == "hardlink":
            (vault / "duplicate").hardlink_to(path)
        elif case == "stream":
            Path(str(path) + ":extra").write_bytes(b"keep")
        elif case == "readonly":
            path.chmod(0o444)
        elif case == "conflict":
            path.write_bytes(SETTINGS + b'[mcp_servers.vaultbridge_local]\ncommand = "synthetic-private-value"')
        elif case == "malformed":
            path.write_bytes(SETTINGS + b"[synthetic-private-value")
        elif case == "shared":
            descriptor = security.ConvertStringSecurityDescriptorToSecurityDescriptor("D:P(A;;FA;;;WD)", 1)
            security.SetFileSecurity(str(path), security.DACL_SECURITY_INFORMATION, descriptor)
        elif case == "project":
            (path.parents[1] / ".git").mkdir()
        before = None if case == "missing" else path.read_bytes()
        dialog = Mock()
        monkeypatch.setattr(win32api, "MessageBox", dialog)
        try:
            assert client.connect(home, text, setup.verified_vault) == client.FAILED
            dialog.assert_called_once()
            message = dialog.call_args.args[1]
            assert "Manual configuration required" in message and "synthetic-private-value" not in message
            assert ("conflict" in message) == (case == "conflict")
            if before is None:
                assert not list(path.parent.iterdir())
            else:
                assert list(path.parent.iterdir()) == [path] and path.read_bytes() == before
        finally:
            if case == "readonly":
                path.chmod(0o600)

    @pytest.mark.parametrize("stage", ["backup", "temporary", "replace", "late_edit"])
    def test_failure_leaves_verified_install_and_no_debris(self, windows_install, monkeypatch, stage):
        import win32file

        home, path, vault, text = windows_install
        write = win32file.WriteFile
        calls = 0

        def write_file(handle, data):
            nonlocal calls
            calls += 1
            if (stage == "backup" and calls == 1) or (stage == "temporary" and calls == 2):
                raise OSError("test")
            if stage == "late_edit" and calls == 2:
                path.write_bytes(b"# external edit")
            return write(handle, data)

        monkeypatch.setattr(win32file, "WriteFile", write_file)
        if stage == "replace":
            monkeypatch.setattr(os, "replace", Mock(side_effect=PermissionError))
        with pytest.raises((ValueError, OSError)):
            client.register(home, text, setup.verified_vault, lambda _: True)
        assert calls == (1 if stage == "backup" else 2)
        assert list(path.parent.iterdir()) == [path]
        assert path.read_bytes() == (b"# external edit" if stage == "late_edit" else SETTINGS)
        assert (home / "client.toml").read_text(encoding="utf-8") == text
        assert setup.verified_vault(home) == vault and not list(vault.iterdir())
