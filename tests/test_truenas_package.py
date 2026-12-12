"""Local rendering against the upstream 1.0.16 schema and 2.3.22 library."""

import importlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from jinja2 import Environment

from app.core.config import Settings
from tests.test_workspace_settings import (
    backend,  # noqa: F401
    browser,
    import_config,
    installation,  # noqa: F401
    provision_account,
    view,
)

PACKAGE = Path(__file__).parents[1] / "ix-dev/community/vaultbridge"


def load(name):
    return yaml.safe_load((PACKAGE / name).read_text(encoding="utf-8"))


def render(values, monkeypatch):
    if not hasattr(os, "uname"):
        monkeypatch.setattr(os, "uname", lambda: SimpleNamespace(release="Linux"), raising=False)
    monkeypatch.syspath_prepend(str(PACKAGE / "templates/library"))
    library = importlib.import_module("base_v2_3_22.render")
    template = Environment(extensions=["jinja2.ext.do"]).from_string(
        (PACKAGE / "templates/docker-compose.yaml").read_text(encoding="utf-8"))
    return json.loads(template.render(values=values | load("ix_values.yaml"),
                                      ix_lib=SimpleNamespace(base=SimpleNamespace(render=library))))


@pytest.mark.parametrize("fixture", ["basic", "host-path-data", "mcp-enabled", "watcher-enabled"])
def test_render(fixture, monkeypatch):
    values = load(f"templates/test_values/{fixture}-values.yaml")
    config = values["vaultbridge"]
    if fixture == "mcp-enabled":
        config["api_key_previous"] = "previous-example-key-for-disposable-render"
        config["additional_envs"] += [{"name": "DASHBOARD_QUICK_CAPTURE_ENABLED", "value": "false"},
                                      {"name": "CANARY", "value": "retained"}]
        values["network"]["web_port"]["port_number"] = 9381
    result = render(values, monkeypatch)
    app = result["services"]["vaultbridge"]
    env = app["environment"]
    assert app["user"] == "568:568"
    assert env["API_KEY"] == config["api_key"] and env["API_KEY_PREVIOUS"] == config["api_key_previous"]
    assert env["ACCOUNT_HTTPS_ORIGIN"] == "https://vaultbridge.example.test"
    assert env["FORWARDED_ALLOW_IPS"] == "192.0.2.15"
    assert env["APP_STATE_PATH"] == "/state" and env["APP_STATE_GUARD_PATH"] == "/continuity"
    assert "/health/live" in str(app["healthcheck"])
    assert int(app["ports"][0]["published"]) == values["network"]["web_port"]["port_number"]
    assert result["x-portals"] == [dict(name="Web UI", scheme="https", host="vaultbridge.example.test",
                                         port=443, path="/ui/")]
    mounts = {row["target"]: row for row in app["volumes"]}
    for name in ("vault", "data", "state", "continuity"):
        assert mounts["/" + name]["source"] == ("/mnt/example/index"
            if name == "data" and fixture == "host-path-data" else values["ix_volumes"][name])
    assert bool(mounts["/vault"].get("read_only")) == (fixture == "host-path-data")
    effective = Settings.from_env(env)
    assert effective.semantic_watch_enabled == (fixture in {"basic", "watcher-enabled"})
    assert effective.mcp_http_enabled == (fixture == "mcp-enabled")
    assert not effective.mcp_write_enabled
    for entry in config["additional_envs"]:
        assert env[entry["name"]] == entry["value"]
    assert render(values, monkeypatch)["services"]["vaultbridge"]["volumes"] == app["volumes"]


def test_upgrade_retains_upstream_fields_and_additional_environment(monkeypatch):
    prior = yaml.safe_load((Path(__file__).parent / "fixtures/vb161f-upstream.yaml").read_text())
    candidate = load("templates/test_values/basic-values.yaml")
    from copy import deepcopy
    upgraded = deepcopy(prior)
    for key in ("state", "continuity"):
        for section in ("storage", "ix_volumes"):
            upgraded[section][key] = candidate[section][key]
    for key in ("https_host", "proxy_peer"):
        upgraded["vaultbridge"][key] = candidate["vaultbridge"][key]
    upgraded["storage"]["additional_storage"] = [
        dict(type="host_path", mount_path="/operator", read_only=True,
             host_path_config=dict(path="/mnt/example/operator", acl_enable=False))]
    for values in (prior, upgraded):
        values["vaultbridge"]["additional_envs"] = [
            {"name": "MCP_HTTP_ENABLED", "value": "true"}, {"name": "MCP_WRITE_ENABLED", "value": "false"},
            {"name": "FORWARDED_ALLOW_IPS", "value": "192.0.2.16"},
            {"name": "STORAGE_IDENTITY_FILE", "value": "/operator/storage.json"},
            {"name": "MAX_NOTE_BYTES", "value": "500000"}]
    result = render(upgraded, monkeypatch)["services"]["vaultbridge"]
    env = result["environment"]
    assert env["FORWARDED_ALLOW_IPS"] == "192.0.2.16"
    assert env["STORAGE_IDENTITY_FILE"] == "/operator/storage.json"
    assert any(v["target"] == "/operator" and v["read_only"] for v in result["volumes"])
    assert env["MAX_NOTE_BYTES"] == "500000"
    assert env["MCP_HTTP_ENABLED"] == "true" and env["MCP_WRITE_ENABLED"] == "false"
    assert int(result["ports"][0]["published"]) == prior["network"]["web_port"]["port_number"]
    assert env["API_KEY"] == prior["vaultbridge"]["api_key"]
    for field in ("vault", "data"):
        assert upgraded["storage"][field] == prior["storage"][field]
    assert Settings.from_env(env).semantic_watch_enabled is False


@pytest.mark.parametrize("mode, supplied, expected", [
    ("fresh", None, True), ("fresh", False, False),
    ("upgrade", False, False), ("upgrade", True, True), ("upgrade", None, False),
])
def test_watcher_import(mode, supplied, expected, installation, backend, monkeypatch, tmp_path):  # noqa: F811
    candidate = load("templates/test_values/basic-values.yaml")
    attrs = next(q for q in load("questions.yaml")["questions"] if q["variable"] == "vaultbridge")["schema"]["attrs"]
    default = next(q for q in attrs if q["variable"] == "watch_enabled")["schema"]["default"]
    assert default is True
    if mode == "upgrade":
        prior = yaml.safe_load((Path(__file__).parent / "fixtures/vb161f-upstream.yaml").read_text())
        config = prior["vaultbridge"]
        if supplied is None:
            del config["watch_enabled"]
        else:
            config["watch_enabled"] = supplied
        saved = tmp_path / "saved.yaml"
        saved.write_text(yaml.safe_dump(prior), encoding="utf-8")
        migration, = load("app_migrations.yaml")["migrations"]
        assert migration["from"]["max_version"] == load("app.yaml")["version"]
        script = PACKAGE / "migrations" / migration["file"]
        migrated = yaml.safe_load(subprocess.check_output([sys.executable, str(script), str(saved)]))
        assert migrated == prior | {"vaultbridge": config | {"watch_enabled": expected}}
        candidate["vaultbridge"].update(migrated["vaultbridge"])
    elif supplied is None:
        assert candidate["vaultbridge"]["watch_enabled"] is default
    else:
        candidate["vaultbridge"]["watch_enabled"] = supplied
    env = render(candidate, monkeypatch)["services"]["vaultbridge"]["environment"]
    assert Settings.from_env(env).semantic_watch_enabled is expected
    # Keep the rendered feature inputs and substitute only the local test storage and model.
    host = Settings.from_env(env).model_copy(update={key: getattr(installation, key) for key in (
        "vault_path", "semantic_data_path", "app_state_path", "app_state_guard_path",
        "storage_identity_file", "semantic_model",
    )})
    _, token = provision_account(host, mode)
    with browser(host, token) as client:
        assert view(client)["preview"]["features"]["semantic_watch_enabled"] is expected
        assert import_config(client)["saved"]["features"]["semantic_watch_enabled"] is expected
