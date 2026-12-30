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


@pytest.mark.parametrize("scenario", ["activate", "expiry", "rejected", "late", "renewal"])
def test_managed_settings_import_and_integrations_under_proxy(new_context, tmp_path, backend, scenario):  # noqa: F811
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
        page.clock.install()
        page.goto(origin + prefix + "/ui/account/settings")
        expect(page.get_by_role("link", name="Open administrator account")).to_be_visible()
        context.add_cookies([{
            "name": "__Host-vaultbridge-admin", "value": tokens.pop(), "url": origin,
            "httpOnly": True, "secure": True, "sameSite": "Strict",
        }])
        page.reload()
        expect(page.locator("#preview")).to_contain_text("Mount allowlist")
        expect(page.locator("#preview")).to_contain_text(str(tmp_path / "vault"))
        expect(page.locator("#preview")).to_contain_text("MCP HTTP Off in Settings")
        expect(page.locator("pre")).to_have_count(0)
        page.locator("#import-button").click()
        expect(page.locator("#status")).to_contain_text("Confirm the mount allowlist")
        page.get_by_label("I confirm the resolved paths and mount allowlist").check()
        page.get_by_role("button", name="Save imported configuration").click()
        expect(page.locator("#changes")).to_contain_text("not scheduled")
        page.locator("#workspaces").get_by_label("Display name").fill("Personal")
        expect(page.locator("#activate")).to_be_hidden()
        expect(page.locator("#changes")).to_contain_text("confirm all pending changes")
        with page.expect_response("**/api/save") as updated:
            page.get_by_role("button", name="Save changes").click()
        assert updated.value.json()["saved"]["number"] == 2
        expect(page.locator("#changes")).to_contain_text("not scheduled")
        expect(page.locator("#activate")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth") == 320
        if scenario == "renewal":
            page.clock.fast_forward(900_000)
            # A restored page obtains a fresh deadline from the live status endpoint.
            with page.expect_response("**/api/configuration?*") as refreshed:
                page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow'))")
            assert refreshed.value.ok
            expect(page.locator("#status")).to_be_empty()
            page.clock.fast_forward(901_000)
            expect(page.locator("#management")).to_be_visible()
            page.clock.fast_forward(900_000)
            expect(page.locator("#management")).to_be_hidden()
            expect(page.locator("#workspaces")).to_be_empty()
            expect(page.locator("#signin")).to_be_visible()
            return
        page.get_by_role("button", name="Open navigation").click()
        page.get_by_role("link", name="Integrations").press("Enter")
        expect(page.locator("#provisioning summary")).to_have_text("Generate a machine key")
        expect(page.locator("#current")).to_be_hidden()
        expect(page.locator("#mcp-url code")).to_have_text(origin + prefix + "/mcp")
        page.locator("#provisioning summary").click()
        if scenario == "activate":
            page.locator("#current").fill("wrong-password-for-test")
            page.locator("#provision").click()
            expect(page.locator("#status")).to_contain_text("Check your administrator password")
            expect(page.locator("#key-result")).to_be_hidden()
            expect(page.locator("#current")).to_have_value("")
        if scenario == "late":
            # Hold the real response until the tab's current deadline has passed.
            def delayed(route):
                result = route.fetch()
                assert result.ok
                page.clock.fast_forward(1_801_000)
                route.fulfill(response=result)

            page.route("**/api/provision", delayed)
        page.get_by_label("Current administrator password").fill(PASSWORD)
        with page.expect_response("**/api/provision") as provision:
            page.get_by_role("button", name="Generate machine key").click()
        assert provision.value.ok
        provision.value.finished()
        if scenario != "late":
            expect(page.locator("#key")).to_have_value(re.compile(r"[A-Za-z0-9_-]{43}"))
            expect(page.locator("#credential-source")).to_contain_text("applied on restart")
            expect(page.locator("#key-result")).to_contain_text("shown only once")
        if scenario == "expiry":
            page.clock.fast_forward(1_801_000)
        elif scenario == "rejected":
            context.clear_cookies()
            with page.expect_response("**/api/configuration?*") as rejected:
                page.locator("#activate").click()
            assert rejected.value.status == 401
        elif scenario == "activate":
            page.get_by_role("button", name="Apply on next restart").click()
            expect(page.locator("#changes")).to_have_text("Restart VaultBridge to apply changes.")
            expect(page.locator("#key-result")).to_be_hidden()
            expect(page.locator("#key")).to_have_value("")
            page.reload()
            expect(page.locator("#changes")).to_have_text("Restart VaultBridge to apply changes.")
            expect(page.locator("#key")).to_have_value("")
            page.get_by_role("button", name="Open navigation").click()
            page.get_by_role("link", name="Settings").click()
            account = page.locator("#account-options")
            expect(account).to_be_visible()
            expect(account).not_to_have_attribute("open", "")
            expect(page.locator("#logout")).to_be_hidden()
            account.locator("summary").press("Enter")
            account.get_by_role("link", name="Manage account").press("Enter")
            expect(page).to_have_url(origin + prefix + "/ui/account/")
            expect(page.locator("#password")).to_be_visible()
            page.get_by_role("link", name="Settings").click()
            expect(account).to_be_visible()
            account.locator("summary").press("Enter")
            with page.expect_response("**/api/logout") as logout:
                page.get_by_role("button", name="Sign out").press("Enter")
            assert logout.value.ok
            expect(page).to_have_url(origin + prefix + "/ui/account/")
            expect(page.locator("#login")).to_be_visible()
            page.goto(origin + prefix + "/ui/account/settings")
            expect(page.locator("#management")).to_be_hidden()
            expect(page.locator("#signin")).to_be_visible()
        if scenario != "activate":
            expect(page.locator("#management")).to_be_hidden()
            expect(page.locator("#signin")).to_be_visible()
            assert page.evaluate("""() => {
              const ids = ['workspaces','machine-permissions','grants','features','preview',
                'credential-source','permission-summary','changes'];
              return ids.every(id => !document.getElementById(id).textContent) &&
                [...document.querySelectorAll('#key,#hosts,#origins,#current,.operator-mount')]
                  .every(node => !node.value && !node.options?.length);
            }""")
        assert page.evaluate("document.documentElement.scrollWidth") == 320
