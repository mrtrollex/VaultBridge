import re
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def _compose_value(filename: str, key: str) -> str:
    text = (REPOSITORY_ROOT / filename).read_text(encoding="utf-8")
    match = re.search(rf"^\s+{re.escape(key)}:\s*([^#\r\n]+)$", text, re.MULTILINE)
    assert match is not None
    return match.group(1).strip().strip('"')


def test_generic_compose_uses_writable_derived_hugging_face_cache():
    assert _compose_value("docker-compose.yml", "user") == "${PUID:-1000}:${PGID:-1000}"
    assert _compose_value("docker-compose.yml", "SEMANTIC_DATA_PATH") == (
        "/data"
    )
    assert _compose_value("docker-compose.yml", "HF_HOME") == (
        "/data/huggingface"
    )


def test_truenas_compose_uses_writable_derived_hugging_face_cache():
    assert _compose_value("compose.truenas.yml", "user") == "568:568"
    assert _compose_value("compose.truenas.yml", "SEMANTIC_DATA_PATH") == "/data"
    assert _compose_value("compose.truenas.yml", "HF_HOME") == "/data/huggingface"


def test_image_default_prepares_dedicated_non_root_cache():
    dockerfile = (REPOSITORY_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "HF_HOME=/data/huggingface" in dockerfile
    assert "install -d -o 568 -g 568 -m 750 /data /data/huggingface" in dockerfile
    assert "USER 568:568" in dockerfile and "chown -R" not in dockerfile


def test_compose_protects_mounts_and_does_not_override_upgrade_inputs():
    import yaml
    for name in ("docker-compose.yml", "compose.truenas.yml"):
        service = yaml.safe_load((REPOSITORY_ROOT / name).read_text())["services"]["obsidian-api"]
        env = service["environment"]
        volumes = {row["target"]: row for row in service["volumes"]}
        assert set(volumes) == {"/vault", "/data", "/state", "/continuity", "/operator"}
        assert all(not row["bind"]["create_host_path"] for row in volumes.values())
        assert volumes["/operator"]["read_only"]
        assert env["APP_STATE_PATH"] == "/state" and env["APP_STATE_GUARD_PATH"] == "/continuity"
        assert env["MCP_HTTP_ENABLED"] is None and env["SEMANTIC_WATCH_ENABLED"] is None
        assert env["FORWARDED_ALLOW_IPS"].startswith("${FORWARDED_ALLOW_IPS:?")
