"""From an uninitialized Community installation through the real TLS account wizard to existing Markdown."""

import json
import re
import sqlite3
import ssl
from contextlib import ExitStack, closing

import httpx
import pytest
from fastapi.testclient import TestClient
from playwright.sync_api import expect

from app.main import create_app
from tests.e2e.named_server import certificate, serve
from tests.test_community_dashboard import DB, KEYS, NOTE
from tests.test_community_upgrade import action, backend, commit, community  # noqa: F401
from tests.test_local_account import PASSWORD, POST, USER, login_data, post, setup_data, status
from tests.test_v160_mcp_http import MARKDOWN, WIKI, request
from tests.test_workspace_settings import change, import_config, view


@pytest.mark.parametrize(("dialects", "restriction"), [
    ([WIKI, MARKDOWN], None), ([MARKDOWN], None), ([WIKI], None), ([WIKI], "relationships"),
    ([WIKI], "read_note"), ([WIKI], "deny"), ([WIKI], "list_notes"),
], ids=["both", "markdown", "wikilink", "no-relationships", "no-read-note", "read-denied", "no-list"])
def test_guided_upgrade(new_context, tmp_path, monkeypatch, community, dialects, restriction):  # noqa: F811
    cert, key = certificate(tmp_path)
    private = []
    profile = json.loads(community["KNOWLEDGE_SPACES_JSON"])
    space = profile["spaces"][0]
    space["dialects"] = dialects
    if restriction == "deny":
        space.update(read="deny", indexing="disabled")
    elif restriction:
        space["capabilities"].remove(restriction)
    community["KNOWLEDGE_SPACES_JSON"] = json.dumps(profile)

    def app_for_port(port):
        form = action(origin=f"https://127.0.0.1:{port}")
        community.update(MCP_HTTP_ALLOWED_HOSTS=f"127.0.0.1:{port}", MCP_HTTP_ALLOWED_ORIGINS=form["origin"])
        _, handoff = commit(community, form, monkeypatch)
        private.append(handoff)
        return create_app()

    with serve(None, cert, key, app_for_port=app_for_port) as port, ExitStack() as stack:
        context = new_context(ignore_https_errors=True, viewport={"width": 360, "height": 780})
        stack.callback(context.close)
        page = context.new_page()
        origin = f"https://127.0.0.1:{port}"
        handoff = private.pop()
        proof = handoff.proof.get_secret_value()
        urls = []
        page.on("request", lambda request: urls.append(request.url))
        page.goto(handoff.wizard)
        page.locator("#setup [name=proof]").fill(proof)
        page.locator("#setup [name=username]").fill(USER)
        page.locator("#setup [name=password]").fill(PASSWORD)
        page.get_by_role("button", name="Create administrator").click()
        page.locator("#login [name=username]").fill(USER)
        page.locator("#login [name=password]").fill(PASSWORD)
        page.get_by_role("button", name="Sign in", exact=True).click()
        summary = page.locator("#upgrade-summary")
        expect(summary).to_contain_text("Write denied")
        expect(summary).to_contain_text(str(tmp_path / "data" / "index"))
        tls = ssl.create_default_context(cafile=str(cert))
        with httpx.Client(base_url=origin, verify=tls, trust_env=False) as client:
            inventory = request(client, "2026-07-28", KEYS[0], "tools/list")
        tools = sorted(tool["name"] for tool in inventory["tools"])
        restricted = restriction in ("read_note", "deny")
        assert ("read_note" in tools) == (not restricted)
        tool_line = summary.locator("p").filter(has_text="MCP tools")
        expected = "MCP tools " + (", ".join(tools) or "None")
        expect(tool_line).to_have_text(expected)
        expect(summary).not_to_contain_text("read_notes")
        expect(page.locator("#preview")).to_be_hidden()
        expect(page.locator("#upgrade-next")).to_be_hidden()
        page.locator("#import-button").click()
        expect(page.locator("#status")).to_contain_text("Confirm the mount allowlist")
        page.locator("#confirm-mounts").check()
        page.locator("#import-button").click()
        expect(page.locator("#changes")).to_contain_text("Import saved")
        expect(page.locator("main")).not_to_contain_text(re.compile("revision|history", re.I))
        guidance = page.locator("#upgrade-next")
        expect(guidance).to_be_visible()
        if restricted or restriction == "list_notes":
            expect(guidance).not_to_contain_text("select an existing note")
            expect(guidance).to_contain_text("note reading disabled" if restricted else "note listing disabled")
            expect(guidance).to_contain_text("Verify the paths and permissions above")
        else:
            expect(guidance).to_contain_text("select an existing note")
        page.reload()
        page.locator("#activate").click()
        expect(page.locator("#changes")).to_have_text("Restart VaultBridge to apply changes.")
        if restricted:
            expect(page.locator("#changes")).not_to_contain_text("check your notes")
        page.reload()
        expect(tool_line).to_have_text(expected)
        if restriction == "list_notes":
            expect(page.locator("#upgrade-check")).to_contain_text("note listing disabled")
            assert not any(url.endswith("/api/list") for url in urls)
        page.locator("#upgrade-open").click()
        expect(page).to_have_url(origin + "/ui/")
        if restriction == "list_notes":
            expect(page.get_by_text("This operation is unavailable in this workspace.").first).to_be_visible()
            expect(page.locator(".doc")).to_have_count(0)
        elif not restricted:
            page.locator(".doc").first.click()
            expect(page.locator("article h1")).to_have_text("Orchard")
            assert page.locator("article details pre").text_content().encode() == NOTE
        assert (tmp_path / "vault" / "Orchard.md").read_bytes() == NOTE
        assert all(url.startswith(origin + "/") and proof not in url for url in urls)
        context.clear_cookies()
        page.goto(origin + "/ui/account/settings?upgrade")
        expect(page.locator("#signin")).to_be_visible()
        expect(summary).to_be_empty()
        expect(page.locator("#upgrade-check")).to_be_empty()


@pytest.mark.parametrize("restart", ["incompatible", "disabled"])
def test_upgrade_runtime_after_restart(new_context, tmp_path, monkeypatch, community, restart):  # noqa: F811
    if restart == "disabled":
        profile = json.loads(community["KNOWLEDGE_SPACES_JSON"])
        profile["spaces"][0]["indexing"] = "disabled"
        community["KNOWLEDGE_SPACES_JSON"] = json.dumps(profile)

    def app_for_port(port):
        origin = f"https://127.0.0.1:{port}"
        monkeypatch.setitem(POST, "Origin", origin)
        _, handoff = commit(community, action(origin=origin), monkeypatch)
        with TestClient(create_app(), base_url=origin) as client:
            assert post(client, "setup", setup_data(handoff.proof.get_secret_value())).status_code == 200
            assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
            assert import_config(client)["saved"]["number"] == 1
            assert change(client, "activate")["queued"]
            cookies = client.cookies
        with TestClient(create_app(), base_url=origin) as client:
            client.cookies.update(cookies)
            assert view(client)["active"]["number"] == 1
        if restart == "incompatible":
            with closing(sqlite3.connect(tmp_path / "data" / "index" / DB)) as db, db:
                db.execute("UPDATE meta SET value='incompatible' WHERE key='index_signature'")
        app = create_app()
        assert (app.state.space_operations is None) == (restart == "incompatible")
        with TestClient(app, base_url=origin) as client:
            client.cookies.update(cookies)
            assert status(client)["phase"] == "account"
            assert view(client)["validation"] == {"default": "available"}
            assert client.get("/health/live").status_code == 200
            assert client.get("/health/ready").status_code == 503
        return create_app()

    with serve(None, *certificate(tmp_path), app_for_port=app_for_port) as port, ExitStack() as stack:
        context = new_context(ignore_https_errors=True)
        stack.callback(context.close)
        page = context.new_page()
        page.goto(f"https://127.0.0.1:{port}/ui/account/?open=upgrade")
        page.locator("#login [name=username]").fill(USER)
        page.locator("#login [name=password]").fill(PASSWORD)
        page.get_by_role("button", name="Sign in", exact=True).click()
        summary = page.locator("#upgrade-summary")
        expect(summary).to_contain_text(str(tmp_path / "data" / "index"))
        changes = page.locator("#changes")
        expect(page.locator("main")).not_to_contain_text(re.compile("revision|history", re.I))
        if restart == "incompatible":
            expect(changes).to_contain_text("Cannot verify workspace access")
            expect(changes).not_to_contain_text("Check your existing clients")
            expect(summary).not_to_contain_text("default · available")
            expect(page.locator("#upgrade-open")).to_be_hidden()
            page.locator("#account-options summary").click()
            page.get_by_role("link", name="Manage account", exact=True).click()
            expect(page.locator("#account")).to_be_visible()
        else:
            expect(changes).to_have_text("Upgrade complete. Check your existing clients.")
            expect(page.locator("#upgrade-check")).to_contain_text("select an existing note")
            for path in ("**/api/spaces", "**/api/list"):
                page.route(path, lambda route: route.abort())
                page.reload()
                expect(changes).to_contain_text("Cannot verify workspace access")
                expect(page.locator("#upgrade-open")).to_be_hidden()
                page.unroute(path)
            page.reload()
            page.locator("#upgrade-open").click()
            page.locator(".doc").first.click()
            assert page.locator("article details pre").text_content().encode() == NOTE
