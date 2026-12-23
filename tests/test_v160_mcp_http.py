"""MCP HTTP discovery and execution for a supervised single-space upgrade."""

import json
from functools import partial
from itertools import product

import pytest
from fastapi.testclient import TestClient

from tests.test_mcp_http import auth
from tests.test_mcp_note_sections import edit
from tests.test_public_space_composition import backend as backend
from tests.test_public_space_composition import capture_arguments
from tests.test_v160_storage import upgrade as upgrade
from tests.test_workspace_settings import rpc

READ = [
    "knowledge_hygiene_scan", "knowledge_query", "list_notes", "read_note", "search_notes",
    "related_notes", "duplicate_candidates",
]
LINKS = ["note_links", "note_backlinks"]
WIKI, MARKDOWN = "obsidian_wikilink", "markdown_link"


def request(client, version, key, method, **params):
    headers = {**auth(key), "MCP-Protocol-Version": version}
    if version == "2026-07-28":
        params["_meta"] = {"io.modelcontextprotocol/protocolVersion": version,
                           "io.modelcontextprotocol/clientCapabilities": {}}
        headers["MCP-Method"] = method
        if "name" in params:
            headers["MCP-Name"] = params["name"]
    response = rpc(client, method, params, auth=headers)
    assert response["id"] == 1 and "error" not in response
    return response["result"]


def call(send, name, arguments, error=None):
    result = send("tools/call", name=name, arguments=arguments)
    if error is None:
        assert not result.get("isError"), result
        return result["structuredContent"]
    assert result["isError"] and "structuredContent" not in result
    assert "winter pruning" not in json.dumps(result)
    message = ("Tool arguments or requested content are invalid." if error == "validation_error"
               else "Operation failed.")
    assert result["content"] == [{"type": "text", "text": f"{error}: {message}"}]


def tool_calls(client, expected):
    for version, key in product(("2025-11-25", "2026-07-28"), ("test-current-secret", "test-previous-secret")):
        send = partial(request, client, version, key)
        if version == "2025-11-25":
            init = send("initialize", protocolVersion=version, capabilities={},
                        clientInfo={"name": "test", "version": "1"})
            assert init["protocolVersion"] == version
        assert [tool["name"] for tool in send("tools/list")["tools"]] == expected
        assert "Orchard.md" in {item["path"] for item in call(send, "list_notes", {})["notes"]}
        assert "winter pruning" in call(send, "read_note", {"path": "Orchard.md"})["content"]
        yield partial(call, send)


@pytest.mark.parametrize("dialects", [[MARKDOWN], [WIKI], [WIKI, MARKDOWN], []])
def test_link_tools_require_wikilinks_without_changing_scope_or_query_grants(upgrade, dialects):
    check_link_tools(upgrade(dialects=dialects), dialects)


def check_link_tools(app, dialects, *, base_url="http://testserver"):
    expected = READ + (LINKS if WIKI in dialects else [])
    with TestClient(app, base_url=base_url) as client:
        client.app.state.space_runtime.scheduler.wait(timeout=15)
        for invoke in tool_calls(client, expected):
            invoke("knowledge_hygiene_scan", {"groups": ["frontmatter"]})
            invoke("search_notes", {"query": "pruning"})
            invoke("related_notes", {"text": "winter pruning"})
            invoke("duplicate_candidates", {"title": "Orchard"})
            for name, path, field, target in [
                ("note_links", "Source.md", "resolved_path", "Orchard.md"),
                ("note_backlinks", "Orchard.md", "source_path", "Source.md"),
            ]:
                for scope in ({}, {"space": "default"}):
                    if WIKI not in dialects:
                        invoke(name, {"path": path, **scope}, "capability_unavailable")
                        continue
                    result = invoke(name, {"path": path, **scope})
                    if scope:
                        assert result["space_id"] == "default"
                        result = result["result"]
                    assert [row[field] for row in result[name.removeprefix("note_")]] == [target]
                invoke(name, {"space": "other", "path": path}, "scope_not_allowed")
                invoke(name, {"space": "default"}, "invalid_request")
                invoke(name, {}, "validation_error")

            for origin in (MARKDOWN, WIKI):
                predicate = {"direction": "outgoing", "origin": origin,
                             "other": {"space_id": "default", "path": "Orchard.md"}}
                query = {"literal_text": "Source", "relationships": [predicate]}
                if origin in dialects:
                    items = invoke("knowledge_query", query)["items"]
                    assert [item["identity"] for item in items] == [{"space_id": "default", "path": "Source.md"}]
                else:
                    invoke("knowledge_query", query, "capability_unavailable")


def test_wikilinks_alone_cannot_grant_relationships(upgrade):
    allowed = ["list_notes", "read_note"]
    with TestClient(upgrade(capabilities=allowed, MCP_WRITE_ENABLED="true")) as client:
        for invoke in tool_calls(client, allowed):
            for name in LINKS:
                for scope in ({}, {"space": "default"}):
                    invoke(name, {"path": "Orchard.md", **scope}, "unsupported_capability")


def test_legacy_write_grants_exclude_later_tools(upgrade):
    with TestClient(upgrade(MCP_WRITE_ENABLED="true")) as client:
        note = client.app.state.settings.vault_path / "Orchard.md"
        original = note.read_bytes()
        section = edit(original, path=note.name, heading="Orchard")
        for invoke in tool_calls(client, READ + LINKS + ["create_note", "append_note"]):
            invoke("read_notes", {"paths": ["Orchard.md"]}, "unsupported_capability")
            invoke("capture_note", capture_arguments(space="default"), "unsupported_capability")
            invoke("update_note_section", section, "unsupported_capability")
        assert note.read_bytes() == original
