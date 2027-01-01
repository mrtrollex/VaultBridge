"""Use the Dashboard with an existing operator-managed v1.6.0 installation."""

import re
from contextlib import ExitStack

import pytest
from playwright.sync_api import expect

from app.main import create_app
from tests.e2e.named_server import certificate, serve
from tests.test_local_account import PASSWORD, settings  # noqa: F401
from tests.test_public_space_composition import backend  # noqa: F401
from tests.test_workspace_settings import browser as account_client
from tests.test_workspace_settings import change, import_config, provision_account


@pytest.mark.parametrize("decision", ["retain", "dismiss"])
def test_inherited_integrations(new_context, tmp_path, settings, backend, decision):  # noqa: F811
    host = settings.model_copy(update={
        "mcp_http_allowed_hosts": ("127.0.0.1:*",),
        "mcp_http_allowed_origins": ("https://127.0.0.1:*",),
        "mcp_write_enabled": True,
    })
    _, token = provision_account(host, "upgrade")
    with account_client(host, token) as client:
        imported = import_config(client)["saved"]
        assert imported["external_keys"] and imported["inherited_http"]
        assert "create_note" in imported["tools"] and "capture_note" not in imported["tools"]
        change(client, "activate")

    def app_for_port(port):
        return create_app(settings=host.model_copy(update={"account_https_origin": f"https://127.0.0.1:{port}"}))

    with serve(None, *certificate(tmp_path), app_for_port=app_for_port) as port, ExitStack() as cleanup:
        origin = f"https://127.0.0.1:{port}"
        context = new_context(ignore_https_errors=True)
        cleanup.callback(context.close)
        context.add_cookies([{
            "name": "__Host-vaultbridge-admin", "value": token, "url": origin,
            "httpOnly": True, "secure": True, "sameSite": "Strict",
        }])
        page = context.new_page()
        page.goto(origin + "/ui/")
        integrations = page.get_by_role("link", name="Integrations")
        expect(integrations).to_be_visible()
        integrations.click()
        expect(page.locator("#credential-source")).to_contain_text("Operator-managed")
        expect(page.locator("#credential-source")).to_be_hidden()
        expect(page.locator("#retain")).to_be_hidden()
        expect(page.locator("#dismiss")).to_be_hidden()
        expect(page.locator("#change-bar")).to_be_hidden()
        expect(page.locator("#mcp-state")).to_contain_text("Configured with inherited rules")
        expect(page.locator("#permission-summary")).to_contain_text("MCP HTTP writes allowed")
        expect(page.locator("#permission-summary")).not_to_contain_text("default")
        page.locator("#provisioning summary").click()
        expect(page.locator("#credential-source")).to_be_visible()
        expect(page.locator("#provision")).to_be_hidden()
        expect(page.locator("#current")).to_be_hidden()
        expect(page.locator("#key-saved")).to_be_hidden()
        # Observe the clipboard write without replacing the user's clipboard.
        page.evaluate("() => { navigator.clipboard.writeText = async text => { window.copied = text; }; }")
        page.get_by_role("button", name="Copy MCP URL").click()
        assert page.evaluate("window.copied") == origin + "/mcp"

        page.get_by_role("link", name="Settings", exact=True).click()
        page.locator("#workspaces").get_by_label("Display name").fill("Personal")
        indexing = page.get_by_label("Automatic indexing", exact=True)
        indexing.set_checked(not indexing.is_checked())
        with page.expect_response("**/api/save") as saved:
            page.locator("#save").click()
        expect(page.locator("#changes")).to_have_text("Restart VaultBridge to apply changes.")
        state = saved.value.json()
        assert state["active"] == imported
        assert not state["queued"] and not state["decisions"]
        assert state["saved"]["spaces"][0]["label"] == "Personal"
        for field in ("hosts", "origins", "inherited_http", "external_keys", "permissions", "tools"):
            assert state["saved"][field] == imported[field]

        page.get_by_label("MCP writes").uncheck()
        with page.expect_response("**/api/save") as updated, page.expect_response("**/api/activate") as scheduled:
            page.locator("#save").click()
        assert updated.value.json()["saved"]["permissions"] == imported["permissions"]
        assert scheduled.value.json()["queued"] and scheduled.value.json()["decisions"] == []
        expect(page.locator("#changes")).to_have_text("Restart VaultBridge to apply changes.")
        page.get_by_role("link", name="Integrations").click()
        summary = page.locator("#permission-summary")
        expect(summary).to_contain_text("Now REST writes allowed · MCP HTTP writes allowed")
        expect(summary).to_contain_text("Pending REST writes allowed · MCP HTTP read only")
        page.locator("#advanced > summary").click()
        page.locator("#decision summary").click()
        expect(page.locator("#hosts")).to_have_value(imported["hosts"][0])
        expect(page.locator("#origins")).to_have_value(imported["origins"][0])
        page.locator("#hosts").fill("changed.example.test:*")
        expect(page.locator("#activate")).to_be_hidden()
        expect(page.locator("#retain")).to_be_disabled()
        with page.expect_response("**/api/save") as invalid:
            page.locator("#save").click()
        assert invalid.value.status == 422
        expect(page.locator("#status")).to_contain_text("Enter exact Hosts and Origins")
        page.locator("#undo").click()
        expect(page.locator("#hosts")).to_have_value(imported["hosts"][0])
        page.route("**/api/permissions", lambda route: route.fulfill(status=503, json={"detail": "try_again"}), times=1)
        with page.expect_response("**/api/configuration?*") as unchanged:
            page.locator("#" + decision).click()
        assert unchanged.value.json()["queued"] and unchanged.value.json()["decisions"] == []
        expect(page.locator("#changes")).to_contain_text("Could not save the access decision")
        expect(page.locator("#changes")).to_contain_text("still scheduled")
        expect(page.locator("#changes")).not_to_contain_text("Restart VaultBridge")
        with page.expect_response("**/api/permissions") as retained:
            page.locator("#" + decision).click()
        assert retained.value.request.post_data_json["current"] == ""
        assert retained.value.json()["queued"] and retained.value.json()["saved"] == unchanged.value.json()["saved"]
        assert retained.value.json()["saved"]["permissions"] == imported["permissions"]
        assert [d["decision"] for d in retained.value.json()["decisions"]] == [decision]
        expect(page.locator("#changes")).to_have_text("Restart VaultBridge to apply changes.")
        expect(page.locator("#retain")).to_be_hidden()
        expect(page.locator("#machine-permissions")).not_to_contain_text(retained.value.json()["decisions"][0]["time"])
        expect(page.locator("main")).not_to_contain_text(re.compile("revision|history", re.I))
        expect(page.locator("#approval-password")).to_be_hidden()
        page.get_by_label("MCP / read_notes", exact=True).check()
        page.locator("#approval-password").fill("wrong-password-for-test")
        with page.expect_response("**/api/permissions") as denied:
            page.locator("#expand").click()
        assert denied.value.status == 401
        expect(page.locator("#status")).to_contain_text("Check your administrator password")
        expect(page.locator("#approval-password")).to_have_value("")
        page.locator("#approval-password").fill(PASSWORD)
        with page.expect_response("**/api/permissions") as approved:
            page.locator("#expand").click()
        result = approved.value.json()
        assert result["active"] == imported and not result["queued"]
        assert result["decisions"][-1]["grants"] == [
            {"workspace": "default", "transport": "mcp", "operation": "read_notes"}
        ]
        assert result["saved"]["tools"] == sorted([*imported["tools"], "read_notes"])
        expect(page.locator("#approval-password")).to_have_value("")
        expect(page.locator("#changes")).to_contain_text("not scheduled")
        page.get_by_role("link", name="Settings").click()
        page.locator("#workspaces").get_by_label("Display name").fill("Updated")
        expect(page.locator("#changes")).to_contain_text("confirm all pending changes")
        with page.expect_response("**/api/save") as edited:
            page.locator("#save").click()
        expect(page.locator("#activate")).to_be_visible()
        assert edited.value.json()["decisions"] == result["decisions"]
        with page.expect_response("**/api/configuration?*") as checked:
            page.reload()
        assert not checked.value.json()["queued"]
