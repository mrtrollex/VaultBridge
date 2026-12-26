"""Published TrueNAS Community 1.0.18 contract, independent of the local ix-dev template.

https://github.com/truenas/apps/tree/5f7592f4a818a656c733eab71ba1b97881e8f84b/trains/community/vaultbridge/1.0.18
The two unmodified upstream files below use the 2.3.22 library specified by app.yaml.
"""

import hashlib
import importlib
import json
from pathlib import Path

import pytest
import yaml

from tests import test_truenas_package as package

PUBLISHED = Path(__file__).parent / "fixtures/community_1018"
IMAGE = "ghcr.io/mrtrollex/vaultbridge:1.7.1@sha256:062361c5b6903494d53fc9aca1a284e02fe573521d82c5a6b44dc29b39ecdf22"


def _values():
    values = yaml.safe_load((PUBLISHED.parent / "vb161f-upstream.yaml").read_text(encoding="utf-8"))
    values["network"]["web_port"]["port_number"] = 30491
    space = dict(
        space_id="default", root="/vault", semantic_data_path="/data", read="allow", write="deny",
        indexing="enabled", dialects=["obsidian_wikilink", "markdown_link"],
        capabilities=["list_notes", "read_note", "literal_search", "relationships", "semantic_retrieval",
                      "knowledge_query", "duplicate_candidates", "hygiene", "append_note"],
    )
    extra = {
        "KNOWLEDGE_SPACES_JSON": json.dumps({"version": 1, "spaces": [space]}),
        "SEMANTIC_MODEL": "BAAI/bge-small-en-v1.5",
        "MCP_HTTP_ENABLED": "true", "MCP_WRITE_ENABLED": "false",
        "MCP_HTTP_ALLOWED_HOSTS": "vaultbridge.example.test",
        "MCP_HTTP_ALLOWED_ORIGINS": "https://vaultbridge.example.test",
    }
    values["vaultbridge"].update(api_key_previous="previous-example-key-for-disposable-render",
                                 additional_envs=[dict(name=k, value=v) for k, v in extra.items()])
    return values


def _render(values, monkeypatch):
    with monkeypatch.context() as patch:
        patch.syspath_prepend(str(package.PACKAGE / "templates/library"))
        patch.setattr(package, "PACKAGE", PUBLISHED)
        return package.render(values, patch)["services"]["vaultbridge"]


def shipped_environment(monkeypatch):
    return _render(_values(), monkeypatch)["environment"]


def test_published_community_profile(monkeypatch):
    for path, digest in {
        "templates/docker-compose.yaml": "e63f7ffbb5ef06ef26bc0c0bc7182c2d48153e51dd274a5e6d9bcd5e2260987b",
        "ix_values.yaml": "30f3f244d683c587d4b9a0ce926857a4bc6cafc8f833d4c208db9e946a36bc21",
    }.items():
        assert hashlib.sha256((PUBLISHED / path).read_text(encoding="utf-8").encode()).hexdigest() == digest
    values = _values()
    app = _render(values, monkeypatch)
    assert app["image"] == IMAGE and app["user"] == "568:568"
    assert int(app["ports"][0]["published"]) == 30491 and "/health/live" in str(app["healthcheck"])
    mounts = {v["target"]: v for v in app["volumes"]}
    assert set(mounts) == {"/vault", "/data"}
    for target, mount in mounts.items():
        assert mount["source"] == values["ix_volumes"][target[1:]] and not mount.get("read_only")
    env = app["environment"]
    assert env["VAULT_PATH"] == "/vault" and env["SEMANTIC_DATA_PATH"] == "/data"
    assert env["HF_HOME"] == "/data/huggingface" and env["SEMANTIC_WATCH_ENABLED"] == "false"
    assert env["API_KEY"] == values["vaultbridge"]["api_key"]
    assert env["API_KEY_PREVIOUS"] == values["vaultbridge"]["api_key_previous"]
    assert not {"VAULTBRIDGE_DATA_LAYOUT", "STORAGE_IDENTITY_FILE", "V160_STORAGE_IDENTITY_JSON",
                "APP_STATE_PATH", "APP_STATE_GUARD_PATH", "ACCOUNT_HTTPS_ORIGIN", "FORWARDED_ALLOW_IPS"} & env.keys()
    for item in values["vaultbridge"]["additional_envs"]:
        assert env[item["name"]] == item["value"]
    assert env["MCP_HTTP_ENABLED"] == "true" and env["MCP_WRITE_ENABLED"] == "false"
    space, = json.loads(env["KNOWLEDGE_SPACES_JSON"])["spaces"]
    assert space["root"] == "/vault" and space["semantic_data_path"] == "/data"
    assert space["space_id"] == "default" and space["indexing"] == "enabled" and space["write"] == "deny"


def test_published_form_environment_limits(monkeypatch):
    form, storage = yaml.safe_load((PUBLISHED / "questions-excerpt.yaml").read_text(encoding="utf-8"))["questions"]
    fields = {item["variable"]: item["schema"] for item in form["schema"]["attrs"]}
    assert set(fields) == {"api_key", "api_key_previous", "watch_enabled", "watch_debounce_seconds", "additional_envs"}
    assert {key for key, schema in fields.items() if schema.get("private")} == {"api_key", "api_key_previous"}
    pair, = fields["additional_envs"]["items"]
    assert [item["variable"] for item in pair["schema"]["attrs"]] == ["name", "value"]
    assert all(not item["schema"].get("private") for item in pair["schema"]["attrs"])
    assert storage["schema"]["attrs"][0]["variable"] == "additional_storage"
    values = _values()
    values["storage"]["additional_storage"] = [
        dict(type="host_path", mount_path="/operator", read_only=True,
             host_path_config=dict(path="/mnt/example/operator", acl_enable=False))]
    extra = values["vaultbridge"]["additional_envs"]
    extra.extend([dict(name="ACCOUNT_HTTPS_ORIGIN", value="https://vaultbridge.example.test"),
                  dict(name="FORWARDED_ALLOW_IPS", value="192.0.2.8")])
    app = _render(values, monkeypatch)
    assert {v["target"] for v in app["volumes"]} == {"/data", "/vault"}
    assert app["environment"]["ACCOUNT_HTTPS_ORIGIN"] == "https://vaultbridge.example.test"
    assert app["environment"]["FORWARDED_ALLOW_IPS"] == "192.0.2.8"
    error = importlib.import_module("base_v2_3_22.error").RenderError
    extra.append(dict(name="SEMANTIC_DATA_PATH", value="/data/index"))
    with pytest.raises(error, match="SEMANTIC_DATA_PATH"):
        _render(values, monkeypatch)
