import re
from contextlib import ExitStack

import pytest
from playwright.sync_api import expect

from app.core.config import Settings
from app.main import create_app
from app.services.account_state import AccountStore
from tests.e2e.named_server import certificate, serve
from tests.test_local_account import NEW, PASSWORD, USER
from tests.test_public_space_composition import backend  # noqa: F401


@pytest.mark.parametrize("prefix", ["", "/proxy"], ids=["root-https", "prefix-https"])
def test_account_wizard_login_tabs_history_and_password_change(new_context, tmp_path, prefix):
    for directory in ("vault", "index", "state", "guard"):
        (tmp_path / directory).mkdir()
    cert, key = certificate(tmp_path)
    proofs = []

    def app_for_port(port):
        settings = Settings(
            vault_path=tmp_path / "vault", semantic_data_path=tmp_path / "index",
            app_state_path=tmp_path / "state", app_state_guard_path=tmp_path / "guard",
            account_https_origin=f"https://127.0.0.1:{port}",
        )
        proofs.append(AccountStore(settings).issue_proof("fresh"))
        app = create_app(settings=settings)

        async def route(scope, receive, send):
            if scope["type"] == "http" and scope["path"].startswith(prefix + "/"):
                scope = {**scope, "root_path": prefix}
            await app(scope, receive, send)

        return route

    with ExitStack() as stack:
        port = stack.enter_context(serve(None, cert, key, app_for_port=app_for_port))
        origin = f"https://127.0.0.1:{port}"
        url = origin + prefix + "/ui/account/"
        context = new_context(ignore_https_errors=True)
        stack.callback(context.close)
        page = context.new_page()
        page.goto(url)
        page.locator("#setup [name=proof]").fill(proofs.pop())
        page.locator("#setup [name=username]").fill(USER)
        page.locator("#setup [name=password]").fill(PASSWORD)
        page.get_by_role("button", name="Create administrator").click()

        def login(tab, password):
            tab.locator("#login [name=username]").fill(USER)
            tab.locator("#login [name=password]").fill(password)
            tab.locator("#login [name=remember]").check()
            tab.get_by_role("button", name="Sign in", exact=True).click()
            expect(tab.locator("#account-username")).to_have_text(USER)

        login(page, PASSWORD)
        cookie, = context.cookies()
        assert cookie["name"] == "__Host-vaultbridge-admin" and cookie["httpOnly"] and cookie["sameSite"] == "Strict"
        assert cookie["secure"] and cookie["path"] == "/" and cookie["expires"] > 0
        assert "__Host-vaultbridge-admin" not in page.evaluate("document.cookie")
        second = context.new_page()
        second.goto(url)
        expect(second.locator("#account-username")).to_have_text(USER)
        page.bring_to_front()
        expect(page.locator("#account-username")).to_have_text(USER)
        page.goto(origin + "/health/live")
        second.bring_to_front()
        expect(second.locator("#account-username")).to_have_text(USER)
        second.get_by_role("button", name="Sign out", exact=True).click()
        expect(second.locator("#login")).to_be_visible()
        page.bring_to_front()
        page.go_back()
        expect(page.locator("#login")).to_be_visible()
        expect(page.locator("#account-username")).to_be_empty()
        login(page, PASSWORD)
        second.bring_to_front()
        expect(second.locator("#account-username")).to_have_text(USER)
        second.locator("#password [name=current]").fill(PASSWORD)
        second.locator("#password [name=password]").fill(NEW)
        second.get_by_role("button", name="Change password and sign out everywhere").click()
        expect(second.locator("#login")).to_be_visible()
        page.bring_to_front()
        expect(page.locator("#login")).to_be_visible()
        expect(page.locator("#account-username")).to_be_empty()
        login(second, NEW)


def test_managed_settings_import_and_integrations_under_proxy(new_context, tmp_path, backend):  # noqa: F811
    from tests.storage_confirmation import confirmed_storage
    from tests.test_local_account import claim, sign_in

    for directory in ("vault", "index", "state", "guard"):
        (tmp_path / directory).mkdir()
    cert, key = certificate(tmp_path)
    prefix = "/proxy"
    tokens = []

    def app_for_port(port):
        settings = Settings(
            vault_path=tmp_path / "vault", semantic_data_path=tmp_path / "index",
            app_state_path=tmp_path / "state", app_state_guard_path=tmp_path / "guard",
            account_https_origin=f"https://127.0.0.1:{port}",
            storage_identity_file=confirmed_storage(
                tmp_path / "storage.json", tmp_path / "vault", tmp_path / "index",
            ),
            mcp_http_enabled=False,
            semantic_model="e6-test",
        )
        store = AccountStore(settings)
        claim(store, store.issue_proof("fresh"))
        tokens.append(sign_in(store))
        app = create_app(settings=settings)

        async def route(scope, receive, send):
            if scope["type"] == "http" and scope["path"].startswith(prefix + "/"):
                scope = {**scope, "root_path": prefix}
            await app(scope, receive, send)

        return route

    with ExitStack() as stack:
        port = stack.enter_context(serve(None, cert, key, app_for_port=app_for_port))
        origin = f"https://127.0.0.1:{port}"
        context = new_context(ignore_https_errors=True, viewport={"width": 320, "height": 780})
        stack.callback(context.close)
        page = context.new_page()
        page.goto(origin + prefix + "/ui/account/settings")
        expect(page.get_by_role("link", name="Open administrator account")).to_be_visible()
        context.add_cookies([{
            "name": "__Host-vaultbridge-admin", "value": tokens.pop(), "url": origin,
            "httpOnly": True, "secure": True, "sameSite": "Strict",
        }])
        page.reload()
        expect(page.locator("#preview")).to_contain_text("mount_allowlist")
        page.get_by_label("I confirm the resolved paths and mount allowlist").check()
        page.get_by_role("button", name="Save imported configuration").click()
        expect(page.locator("#revisions")).to_contain_text("Saved revision")
        page.locator("#workspaces").get_by_label("Display name").fill("Personal")
        page.get_by_role("button", name="Validate and save settings").click()
        expect(page.locator("#status")).to_have_text("Changes saved.")
        page.get_by_role("link", name="Integrations").click()
        expect(page.get_by_role("heading", name="Machine credentials")).to_be_visible()
        page.get_by_label("Current administrator password").fill(PASSWORD)
        page.get_by_role("button", name="Generate machine key").click()
        expect(page.locator("#key")).to_have_value(re.compile(r"[A-Za-z0-9_-]{43}"))
        page.get_by_role("button", name="Activate at next restart").click()
        expect(page.locator("#revisions")).to_contain_text("Restart VaultBridge")
        assert page.evaluate("document.documentElement.scrollWidth") == 320
