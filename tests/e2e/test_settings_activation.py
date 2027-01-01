"""Exercise the Settings save and restart flow against a disposable TLS service."""

import json
import re
from contextlib import closing, contextmanager

import pytest
from playwright.sync_api import expect

from app.main import create_app
from tests.e2e.named_server import certificate, serve
from tests.test_local_account import ORIGIN, PASSWORD
from tests.test_public_space_composition import backend  # noqa: F401
from tests.test_workspace_settings import browser as account_client
from tests.test_workspace_settings import change, import_config, installation, provision_account, settings_edit, view  # noqa: F401

RESTART = "Restart VaultBridge to apply changes."
WRITES = (
    "/preferences", "/save", "/activate", "/permissions", "/import", "/provision",
    "/discard", "/recover_configuration", "/capture",
)


def prepare_machine(client, original, tmp_path, grants, *, disable_index=False):
    space = {**original["spaces"][0], "space_id": "other", "root": str(tmp_path / "other"),
             "semantic_data_path": str(tmp_path / "other-index")}
    edit = settings_edit(original, spaces=[space], mounts=[space["root"], space["semantic_data_path"]],
                         hosts=["vaultbridge.example.test"], origins=[ORIGIN])
    change(client, "save", edit)
    change(client, "provision", {"current": PASSWORD})
    if grants:
        change(client, "permissions", {
            "decision": "expand", "current": PASSWORD,
            "grants": [{"workspace": "other", "transport": t, "operation": op} for t, op in grants],
        })
    if disable_index:
        space["indexing"] = "disabled"
        change(client, "save", edit)
    change(client, "activate")


@pytest.fixture
def settings_service(new_context, tmp_path, installation, backend):  # noqa: F811
    installation = installation.model_copy(update={"semantic_watch_enabled": False})
    _, token = provision_account(installation, "fresh")

    tls = certificate(tmp_path)

    @contextmanager
    def open_settings(source=installation):
        def app_for_port(port):
            return create_app(settings=source.model_copy(update={"account_https_origin": f"https://127.0.0.1:{port}"}))

        with (
            serve(None, *tls, app_for_port=app_for_port) as port,
            closing(new_context(ignore_https_errors=True)) as context,
        ):
            origin = f"https://127.0.0.1:{port}"
            context.add_cookies([{
                "name": "__Host-vaultbridge-admin", "value": token, "url": origin,
                "httpOnly": True, "secure": True, "sameSite": "Strict",
            }])
            page = context.new_page()
            writes = []

            def record(request):
                if request.url.endswith(WRITES):
                    writes.append(request)

            page.on("request", record)
            with page.expect_response("**/api/configuration?*") as response:
                page.goto(origin + "/ui/account/settings")
            state = response.value.json()
            expect(page.locator("#import-button" if state["preview"] else "#features")).to_be_visible()
            assert not writes
            yield page, state, writes

    return installation, token, open_settings


@pytest.fixture
def managed(settings_service, tmp_path):
    host, token, open_settings = settings_service
    with account_client(host, token) as client:
        original = import_config(client)["saved"]
        assert original["number"] == 1
        assert change(client, "activate")["queued"]

    def settings_page(*, grants=None, disable_index=False):
        if grants is not None:
            # Start a workspace with just the requested grants, using real approvals and activation.
            with account_client(host, token) as client:
                prepare_machine(client, original, tmp_path, grants, disable_index=disable_index)
        return open_settings()

    return host, original, settings_page


@pytest.mark.parametrize("running, proposed, can_capture", [
    ("allow", "allow", True), ("deny", "deny", True),
    ("deny", "allow", True), ("allow", "deny", True),
    pytest.param("allow", "allow", False, id="writable-without-capture"),
])
def test_capture_through_first_import(settings_service, running, proposed, can_capture):
    host, _, open_settings = settings_service
    space = {
        "space_id": "default", "root": str(host.vault_path), "semantic_data_path": str(host.semantic_data_path),
        "read": "allow", "write": running, "indexing": "disabled", "dialects": [],
        "capabilities": ["read_note", "list_notes"],
    }
    if can_capture:
        space["capabilities"].append("capture")
    available_now = running == "allow" and can_capture
    source = host.model_copy(update={
        "knowledge_spaces_json": json.dumps({"version": 1, "spaces": [space]}), "dashboard_quick_capture_enabled": True,
    }).parse_space_configuration()

    def check_capture(page, available):
        control = page.locator("aside [data-action=capture]")
        link = page.locator("#open-capture")
        expect(page.locator("#connections")).to_be_visible()
        expect(control).to_be_visible(visible=available)
        expect(link).to_be_visible(visible=available)
        with page.expect_response("**/api/spaces") as discovery:
            if available:
                link.click()
            else:
                page.goto(page.url.split("/account/")[0] + "/#quick-capture")
        permissions = discovery.value.json()
        assert permissions["capture"] is True
        assert (permissions["capture_access"]["default"] == "allowed") is available
        expect(page.locator("main h1")).to_have_text("Home")
        expect(control).to_be_visible(visible=available)
        dialog = page.locator("#quick-capture")
        expect(dialog).to_be_visible(visible=available)
        if available:
            expect(dialog.locator("select")).to_have_value("default")
            page.keyboard.press("Escape")
            control.click()
            expect(dialog).to_be_visible()
            expect(dialog.locator("select")).to_have_value("default")
            expect(dialog.locator("option:checked")).to_have_js_property("disabled", False)
            page.keyboard.press("Escape")
        page.get_by_role("link", name="Integrations").click()
        expect(page.locator("#connections")).to_be_visible()
        expect(link).to_be_visible(visible=available)

    def edit_write(page, write):
        page.get_by_role("link", name="Settings").click()
        page.get_by_role("combobox", name="Write").select_option(write)
        with page.expect_response("**/api/save") as saved:
            page.locator("#save").click()
        assert saved.value.json()["saved"]["spaces"][0]["write"] == write
        expect(page.locator("#activate")).to_be_visible()
        page.get_by_role("link", name="Integrations").click()
        check_capture(page, available_now)

    with open_settings(source) as (page, initial, writes):
        assert initial["preview"]["spaces"][0]["write"] == running
        page.get_by_role("link", name="Integrations").click()
        check_capture(page, available_now)
        page.locator("#confirm-mounts").check()
        page.locator("#import-button").click()
        expect(page.locator("#activate")).to_be_visible()
        check_capture(page, available_now)
        if running != proposed:
            edit_write(page, proposed)
        page.locator("#activate").click()
        expect(page.locator("#changes")).to_have_text(RESTART)
        page.reload()
        check_capture(page, available_now)
        expected = ["import", "save", "activate"] if running != proposed else ["import", "activate"]
        assert [r.url.split("/")[-1] for r in writes] == expected

    # Leave the legacy JSON in place. The first restart must use the activated policy.
    with open_settings(source) as (page, state, writes):
        assert state["active"]["spaces"][0]["write"] == proposed
        assert not state["queued"] and not state["saved"]
        page.get_by_role("link", name="Integrations").click()
        check_capture(page, proposed == "allow" and can_capture)
        assert not writes
        if running != "deny" or proposed != "deny":
            return
        # A later edit must also respect the active denial until the next restart.
        edit_write(page, "allow")
        page.locator("#activate").click()
        expect(page.locator("#changes")).to_have_text(RESTART)
        check_capture(page, available=False)
        assert [r.url.split("/")[-1] for r in writes] == ["save", "activate"]

    with open_settings(source) as (page, state, writes):
        assert state["active"]["spaces"][0]["write"] == "allow"
        page.get_by_role("link", name="Integrations").click()
        check_capture(page, available=True)
        assert not writes


def test_import_failure_and_confirmed_retry(settings_service):
    _, _, open_settings = settings_service
    with open_settings() as (page, initial, writes):
        changes = page.locator("#changes")
        confirm = page.locator("#confirm-mounts")
        save = page.locator("#import-button")
        confirm.check()
        page.route("**/api/import", unavailable, times=1)
        with page.expect_response("**/api/configuration?*") as checked:
            save.click()
        latest = checked.value.json()
        assert writes[0].response().status == 503
        assert latest["preview"] == initial["preview"] and not latest["saved"] and not latest["active"]
        expect(page.locator("#status")).to_contain_text("No settings have been saved or scheduled")
        expect(changes).to_contain_text("Could not save the import")
        expect(changes).to_contain_text("confirm the mount allowlist")
        expect(confirm).not_to_be_checked()
        save.click()
        expect(page.locator("#status")).to_contain_text("Confirm the mount allowlist")
        assert len(writes) == 1
        confirm.check()
        with page.expect_response("**/api/import") as imported:
            save.click()
        assert imported.value.json()["saved"] and not imported.value.json()["queued"]
        expect(changes).to_contain_text("not scheduled")
        expect(page.locator("#activate")).to_be_visible()
        assert [r.url.split("/")[-1] for r in writes] == ["import", "import"]
        assert all(r.post_data_json["preview_token"] == initial["preview_token"] for r in writes)


@pytest.mark.parametrize("outcome", ["conflict", "lost"])
def test_import_requires_review(settings_service, outcome):
    _, _, open_settings = settings_service
    with open_settings() as (page, _, writes):
        changes = page.locator("#changes")
        save = page.locator("#import-button")
        page.locator("#confirm-mounts").check()
        if outcome == "conflict":
            other = page.context.new_page()
            other.goto(page.url)
            other.locator("#confirm-mounts").check()
            other.locator("#import-button").click()
            other.locator("#workspaces").get_by_label("Display name").fill("Other tab")
            other.locator("#save").click()
            other.locator("#activate").click()
            expect(other.locator("#changes")).to_have_text(RESTART)
        else:
            page.route("**/api/import", lose_response, times=1)
            page.route("**/api/configuration?*", lambda route: route.abort(), times=1)
            save.click()
            expect(changes).to_contain_text("Could not verify")
            expect(save).to_be_disabled()
        with page.expect_response("**/api/configuration?*") as checked:
            if outcome == "lost":
                page.get_by_role("button", name="Check again").click()
            else:
                save.click()
        latest = checked.value.json()
        assert checked.value.request.method == "GET"
        if outcome == "conflict":
            assert writes[0].response().status == 409 and latest["queued"]
            assert writes[0].response().json()["detail"] == "configuration_changed"
            expect(changes).to_contain_text("changed elsewhere")
            expect(changes).to_contain_text("import was not saved")
        else:
            assert latest["saved"] and not latest["queued"]
            expect(changes).to_contain_text("Could not confirm the import")
        expect(save).to_be_disabled()
        expect(page.locator("#activate")).to_be_hidden()
        expect(changes).not_to_contain_text(RESTART)
        with page.expect_response("**/api/configuration?*") as read:
            page.get_by_role("button", name="Load latest settings").click()
        assert read.value.request.method == "GET"
        if outcome == "conflict":
            expect(page.locator("#workspaces").get_by_label("Display name")).to_have_value("Other tab")
        else:
            expect(changes).to_contain_text("not scheduled")
        assert [r.url.split("/")[-1] for r in writes] == ["import"]


def toggle_indexing(page):
    # Exercise the actual staged save path even when a display name can change immediately.
    control = page.get_by_label("Automatic indexing", exact=True)
    control.set_checked(not control.is_checked())


@pytest.mark.parametrize("lost", [False, True])
def test_preferences_apply_without_restart(managed, lost):
    _, original, settings_page = managed
    with settings_page() as (page, initial, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Fieldwork")
        page.locator("#features").get_by_label("Quick Capture").uncheck()
        expect(page.locator("#changes")).to_have_text("Changes apply immediately.")
        if lost:
            page.route("**/api/preferences", lose_response, times=1)
        page.get_by_role("button", name="Save changes").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        expect(page.locator("#change-bar")).to_be_hidden()
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        with page.expect_response("**/api/configuration?*") as response:
            page.reload()
        result = response.value.json()
        assert result["serial"] == initial["serial"] + 1 and not result["queued"] and result["saved"] is None
        assert result["active"]["number"] == original["number"]
        expect(name).to_have_value("Fieldwork")
        page.get_by_role("link", name="Integrations").click()
        expect(page.locator("#clip-state")).to_contain_text("Quick Capture is off")
        page.get_by_role("link", name="Home", exact=True).click()
        expect(page.locator(".workspace-name")).to_have_text("Fieldwork")
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        assert [r.url.split("/")[-1] for r in writes] == ["preferences"]
    with settings_page() as (page, state, writes):
        assert state["active"] == result["active"]
        page.locator("#features").get_by_label("Quick Capture").check()
        page.locator("#workspaces").get_by_label("Display name").fill("")
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        expect(page.locator("aside [data-action=capture]")).to_be_visible()
        page.get_by_role("link", name="Home", exact=True).click()
        expect(page.locator("main h1")).to_have_text("Home")
        expect(page.locator(".workspace-name")).to_be_hidden()
        assert [r.url.split("/")[-1] for r in writes] == ["preferences"]


def test_preference_conflict_keeps_edits(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Local")
        other = page.context.new_page()
        other.goto(page.url)
        other.locator("#workspaces").get_by_label("Display name").fill("Other")
        other.locator("#save").click()
        expect(other.locator("#status")).to_have_text("Settings applied.")
        page.locator("#save").click()
        expect(page.locator("#changes")).to_contain_text("changed elsewhere")
        expect(name).to_have_value("Local")
        expect(page.locator("#activate")).to_be_hidden()
        assert [r.url.split("/")[-1] for r in writes] == ["preferences"]
        assert writes[0].response().status == 409


@pytest.mark.parametrize("outcome", ["aborted", "unavailable", "conflict", "different", "offline"])
def test_verify_preferences_once_without_replay(managed, outcome):
    _, _, settings_page = managed
    with settings_page() as (page, initial, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Local")
        reads = []
        page.on("request", lambda r: reads.append(r) if "/api/configuration?" in r.url else None)

        def interrupt(route):
            if outcome == "unavailable":
                return unavailable(route)
            if outcome == "different":
                data = route.request.post_data_json
                data["capture"] = not data["capture"]
                assert route.fetch(post_data=data).ok
            if outcome == "conflict":
                # Even if the other tab chose the same values, a rejected save did not succeed.
                assert route.fetch().ok
                return route.fulfill(status=409, body="")
            route.abort()

        page.route("**/api/preferences", interrupt, times=1)
        if outcome == "offline":
            page.route("**/api/configuration?*", lambda route: route.abort(), times=1)
            page.locator("#save").click()
            expect(page.locator("#changes")).to_contain_text("Editing is paused")
            expect(name).to_be_disabled()
            assert len(reads) == len(writes) == 1
            reads.clear()
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#recheck" if outcome == "offline" else "#save").click()
        expect(page.locator("#management")).not_to_have_attribute("inert", "")
        expect(page.locator("#activate")).to_be_hidden()
        expect(name).to_have_value("Local")
        assert len(writes) == len(reads) == 1
        if outcome in {"different", "conflict"}:
            expect(page.locator("#changes")).to_contain_text("changed elsewhere")
            expect(page.locator("#status")).to_be_empty()
            return
        assert checked.value.json() == initial
        expect(page.locator("#status")).to_contain_text("not saved")
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        assert [r.url.split("/")[-1] for r in writes] == ["preferences", "preferences"]
        assert len(reads) == 1


HOLD_SPACES = """
    const channel = new BroadcastChannel("vaultbridge.admin-account.v1");
    channel.onmessage = event => { if (Number.isSafeInteger(event.data?.preferences)) window.announced = true; };
    const send = window.fetch;
    window.fetch = async (...args) => {
        const response = await send(...args);
        if (response.url.endsWith("/api/spaces") && !window.releaseSpaces) {
            await new Promise(resolve => { window.releaseSpaces = resolve; });
        }
        return response;
    };
"""


@pytest.mark.parametrize("early", ["shortcut", "hash", "inbox-shortcut", "capture-search"])
def test_navigation_before_first_discovery(managed, early):
    _, _, settings_page = managed
    with settings_page() as (page, _, _):
        page.add_init_script(HOLD_SPACES)
        start = "#inbox" if early == "inbox-shortcut" else ""
        page.goto(page.url.removesuffix("account/settings") + start)
        page.wait_for_function("() => !!window.releaseSpaces")
        if early.endswith("shortcut"):
            page.keyboard.press("/")
        else:
            for target in (["quick-capture", "search"] if early == "capture-search" else ["search"]):
                page.evaluate("""target => new Promise(resolve => {
                    window.addEventListener("hashchange", () => resolve(), {once: true});
                    location.hash = target;
                })""", target)
        page.evaluate("window.releaseSpaces()")
        expect(page.locator("main h1")).to_have_text("Search")
        expect(page.locator("#quick-capture")).to_be_hidden()
        expect(page.get_by_role("searchbox")).to_be_visible()
        page.locator("nav").get_by_role("button", name="Home").click()
        expect(page.locator(".doc")).to_have_count(1)
        expect(page.locator("#scope")).to_be_hidden()


@pytest.mark.parametrize("enable, denied", [(False, False), (True, False), (False, True)])
def test_dashboard_reconciles_missed_notification_on_next_read(managed, enable, denied):
    _, _, settings_page = managed
    with settings_page() as (page, _, _):
        switch = page.locator("#features").get_by_label("Quick Capture")
        if enable:
            switch.uncheck()
            page.locator("#save").click()
            expect(page.locator("#status")).to_have_text("Settings applied.")
        dashboard = page.context.new_page()
        dashboard.goto(page.url.removesuffix("account/settings") + "#inbox")
        capture = dashboard.locator("aside [data-action=capture]")
        expect(dashboard.locator("main h1")).to_have_text("Inbox")
        expect(dashboard.get_by_text("No notes found.")).to_be_visible()
        expect(capture).to_be_visible(visible=not enable)
        discoveries = []
        dashboard.on("request", lambda r: discoveries.append(r) if r.url.endswith("/api/spaces") else None)

        # The server commits, but the Settings tab closes before it can announce the response.
        page.evaluate("""() => {
            const send = window.fetch;
            window.fetch = async (...args) => {
                const response = await send(...args);
                if (response.url.endsWith("/api/preferences")) await new Promise(() => {});
                return response;
            };
        }""")
        page.locator("#workspaces").get_by_label("Display name").fill("Marsh")
        switch.set_checked(enable)
        with page.expect_response("**/api/preferences") as committed:
            page.locator("#save").click()
        assert committed.value.ok
        page.close()
        assert not discoveries

        def deny_list(route):
            data = route.request.post_data_json
            data["spaces"] = ["unavailable"]
            route.continue_(post_data=json.dumps(data))

        if denied:
            statuses = []
            dashboard.on("response", lambda r: statuses.append(r.status) if r.url.endswith("/api/list") else None)
            dashboard.route("**/api/list", deny_list)
        nav = dashboard.locator("nav")
        nav.get_by_role("button", name="Home").click()
        if denied:
            expect(dashboard.get_by_text("Access denied for this workspace.")).to_have_count(2)
            assert statuses == [403, 403]
            dashboard.unroute("**/api/list", deny_list)
        else:
            expect(dashboard.locator(".doc")).to_have_count(1)
        expect(dashboard.locator(".workspace-name")).to_have_text("Marsh")
        expect(capture).to_be_visible(visible=enable)
        nav.get_by_role("button", name="Inbox").click()
        expect(dashboard.get_by_text("No notes found.")).to_be_visible()
        assert len(discoveries) == 1


@pytest.mark.parametrize("newer", [False, True])
def test_home_shares_pending_preference_discovery(managed, newer):
    _, _, settings_page = managed
    with settings_page() as (page, _, _):
        dashboard = page.context.new_page()
        dashboard.goto(page.url.removesuffix("account/settings") + "#inbox")
        expect(dashboard.get_by_text("No notes found.")).to_be_visible()
        discoveries = []
        dashboard.on("request", lambda r: discoveries.append(r) if r.url.endswith("/api/spaces") else None)
        dashboard.evaluate("() => {" + HOLD_SPACES + "}")
        page.locator("#workspaces").get_by_label("Display name").fill("Lakes")
        page.locator("#save").click()
        dashboard.wait_for_function("() => !!window.releaseSpaces")

        # Both Home lists can see the same commit, or a later one the tab missed.
        if newer:
            expect(page.locator("#status")).to_have_text("Settings applied.")
            page.evaluate("() => { BroadcastChannel.prototype.postMessage = () => {}; }")
            page.locator("#workspaces").get_by_label("Display name").fill("Wetlands")
            page.locator("#features").get_by_label("Quick Capture").uncheck()
            page.locator("#save").click()
            expect(page.locator("#status")).to_have_text("Settings applied.")
        else:
            dashboard.route("**/api/spaces", lambda route: route.fulfill(status=429, json={"detail": "try_again"}))
        dashboard.locator("nav").get_by_role("button", name="Home").click()
        expect(dashboard.locator(".doc")).to_have_count(1)
        expect(dashboard.get_by_text("No notes found.")).to_be_visible()
        dashboard.evaluate("window.releaseSpaces()")
        expect(dashboard.locator(".workspace-name")).to_have_text("Wetlands" if newer else "Lakes")
        expect(dashboard.locator("aside [data-action=capture]")).to_be_visible(visible=not newer)
        assert len(discoveries) == (2 if newer else 1)


def test_rejected_capture_reconciles_missed_preferences_without_losing_draft(managed):
    host, _, settings_page = managed
    with settings_page() as (page, _, _):
        dashboard = page.context.new_page()
        dashboard.goto(page.url.removesuffix("account/settings") + "#quick-capture")
        dialog = dashboard.locator("#quick-capture")
        title, source = dialog.get_by_label("Title"), dialog.get_by_label("Source URL")
        title.fill("Local draft")
        source.fill("ftp://example.invalid")
        switch = page.locator("#features").get_by_label("Quick Capture")
        switch.uncheck()
        page.locator("#save").click()
        expect(dashboard.locator(".capture-reason")).to_contain_text("Quick Capture is off")

        # Miss only the re-enable notification. The rejected write is the next server contact.
        page.evaluate("() => { BroadcastChannel.prototype.postMessage = () => {}; }")
        page.locator("#workspaces").get_by_label("Display name").fill("Wetlands")
        switch.check()
        with page.expect_response("**/api/preferences") as committed:
            page.locator("#save").click()
        assert committed.value.ok
        discoveries = []
        dashboard.on("request", lambda r: discoveries.append(r) if r.url.endswith("/api/spaces") else None)
        for _ in range(2):
            with dashboard.expect_response("**/api/capture") as rejected:
                dialog.get_by_text("Save to Inbox").click()
            assert rejected.value.status == 422
            expect(dialog.get_by_role("status")).to_contain_text("Check the title")
            expect(dashboard.locator(".workspace-name")).to_have_text("Wetlands")
            expect(dashboard.locator("aside [data-action=capture]")).to_be_visible()
            expect(title).to_have_value("Local draft")
            expect(source).to_have_value("ftp://example.invalid")
        assert len(discoveries) == 1
        assert not list((host.vault_path / "Inbox").rglob("*.md"))


def test_dashboard_retries_failed_preference_discovery_on_navigation(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, _):
        other = page.context.new_page()
        other.goto(page.url.removesuffix("account/settings"))
        expect(other.locator("aside [data-action=capture]")).to_be_visible()
        other.route("**/api/spaces", lambda route: route.fulfill(status=429, json={"detail": "try_again"}), times=1)
        page.locator("#workspaces").get_by_label("Display name").fill("Lakes")
        page.locator("#features").get_by_label("Quick Capture").uncheck()
        with other.expect_response("**/api/spaces") as failed:
            page.locator("#save").click()
        assert failed.value.status == 429
        expect(page.locator("#status")).to_have_text("Settings applied.")
        nav = other.locator("nav")
        nav.get_by_role("button", name="Inbox").click()
        nav.get_by_role("button", name="Home").click()
        expect(other.locator(".workspace-name")).to_have_text("Lakes")
        expect(other.locator("aside [data-action=capture]")).to_be_hidden()


@pytest.mark.parametrize("target", ["", "account/integrations"], ids=["home", "integrations"])
def test_delayed_discovery_cannot_undo_preferences(managed, target):
    _, _, settings_page = managed
    with settings_page() as (page, _, _):
        other = page.context.new_page()
        # Hold the first real response until the other tab's commit has been announced.
        other.add_init_script(HOLD_SPACES)
        other.goto(page.url.removesuffix("account/settings") + target)
        other.wait_for_function("() => !!window.releaseSpaces")
        page.locator("#workspaces").get_by_label("Display name").fill("Wetlands")
        page.locator("#features").get_by_label("Quick Capture").uncheck()
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        other.wait_for_function("() => window.announced")
        other.evaluate("window.releaseSpaces()")
        if target:
            expect(other.locator("#clip-state")).to_contain_text("Quick Capture is off")
        else:
            expect(other.locator(".workspace-name")).to_have_text("Wetlands")
        expect(other.locator("aside [data-action=capture]")).to_be_hidden()


def test_reload_preferences_after_conflict_without_notification(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        def concurrent_save(route):
            data = route.request.post_data_json
            data.update(capture=False, labels={"default": "Remote"})
            assert route.fetch(post_data=data).ok
            route.continue_()

        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Local")
        page.route("**/api/preferences", concurrent_save, times=1)
        page.locator("#save").click()
        expect(page.locator("#changes")).to_contain_text("changed elsewhere")
        expect(name).to_have_value("Local")
        page.get_by_role("button", name="Load latest settings").click()
        expect(name).to_have_value("Remote")
        expect(page.locator("#features").get_by_label("Quick Capture")).not_to_be_checked()
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        assert len(writes) == 1 and writes[0].response().status == 409


def test_diagnostics_follow_missed_preferences_but_keep_the_original_form(managed):
    _, _, settings_page = managed
    with settings_page() as (page, initial, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Local")
        page.locator("#advanced > summary").click()
        expect(page.locator("#index-status")).to_contain_text("Semantic index")
        other = page.context.new_page()
        other.goto(page.url)
        other.evaluate("() => { BroadcastChannel.prototype.postMessage = () => {}; }")
        discoveries = []
        page.on("request", lambda r: discoveries.append(r) if r.url.endswith("/api/spaces") else None)
        capture = page.locator("aside [data-action=capture]")
        for enabled in (False, True):
            other.locator("#workspaces").get_by_label("Display name").fill("Remote")
            other.locator("#features").get_by_label("Quick Capture").set_checked(enabled)
            other.locator("#save").click()
            expect(other.locator("#status")).to_have_text("Settings applied.")
            expect(capture).to_be_visible(visible=not enabled)
            with page.expect_response("**/api/index") as index:
                page.locator("#refresh").click()
            assert index.value.ok
            expect(capture).to_be_visible(visible=enabled)
            expect(name).to_have_value("Local")
            expect(page.locator("#features").get_by_label("Quick Capture")).to_be_checked()
        page.locator("#refresh").click()
        expect(page.locator("#refresh")).to_be_enabled()
        assert len(discoveries) == 2
        page.locator("#save").click()
        expect(page.locator("#changes")).to_contain_text("changed elsewhere")
        expect(name).to_have_value("Local")
        assert len(writes) == 1 and writes[0].response().status == 409
        assert writes[0].post_data_json["serial"] == initial["serial"]


def test_diagnostics_retry_after_rate_limit_preserves_draft(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        discoveries = []
        page.on("request", lambda r: discoveries.append(r) if r.url.endswith("/api/spaces") else None)
        page.route("**/api/spaces", lambda route: route.fulfill(status=429, json={"detail": "try_again"}), times=2)
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("First")
        page.locator("#save").click()
        expect(page.locator("#status")).to_contain_text("Could not check workspace access")
        page.locator("#advanced > summary").click()
        retry = page.get_by_role("button", name="Refresh status")
        expect(page.locator("#index-status")).to_contain_text("Workspace access unavailable")
        expect(retry).to_be_enabled()
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        name.fill("Unsaved")
        toggle_indexing(page)
        guidance = page.locator("#changes")
        expect(guidance).to_have_text("Save first, then confirm all pending changes for the next restart.")
        assert len(discoveries) == 1
        with page.expect_response("**/api/spaces") as limited:
            retry.click()
        assert limited.value.status == 429
        expect(retry).to_be_enabled()
        assert len(discoveries) == 2
        with page.expect_response("**/api/index") as index:
            retry.click()
        assert index.value.request.post_data_json["spaces"] == ["default"]
        expect(page.locator("#index-status")).to_contain_text("Semantic index")
        expect(page.locator("aside [data-action=capture]")).to_be_visible()
        expect(retry).to_be_enabled()
        expect(name).to_have_value("Unsaved")
        assert len(discoveries) == 3 and len(writes) == 1
        expect(guidance).to_have_text("Changes apply on the next restart.")
        page.locator("#save").click()
        expect(guidance).to_have_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["preferences", "save", "activate"]


def test_discovery_failure_does_not_stage_preferences(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        page.route("**/api/spaces", lambda route: route.fulfill(status=429, json={"detail": "try_again"}), times=1)
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("First")
        page.locator("#save").click()
        expect(page.locator("#status")).to_contain_text("Could not check workspace access")
        page.locator("#advanced > summary").click()
        expect(page.locator("#index-status")).to_contain_text("Workspace access unavailable")
        expect(page.locator("#refresh")).to_be_enabled()
        name.fill("Second")
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        expect(page.locator("#change-bar")).to_be_hidden()
        assert [r.url.split("/")[-1] for r in writes] == ["preferences"] * 2
        expect(page.locator("#refresh")).to_be_enabled()
        expect(page.locator("#index-status")).to_contain_text("Semantic index")


@pytest.mark.parametrize("field", ["validation", "permissions"])
def test_incomplete_preference_response_uses_original_form_for_readback(managed, field):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        def incomplete(route):
            result = route.fetch().json()
            if field == "permissions":
                del result["active"]["permissions"]["rest"]
            else:
                del result["validation"]
            route.fulfill(json=result)

        page.route("**/api/preferences", incomplete, times=1)
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Wetlands")
        reads = []
        page.on("request", lambda r: reads.append(r) if "/api/configuration?" in r.url else None)
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        expect(page.locator("#change-bar")).to_be_hidden()
        expect(name).to_have_value("Wetlands")
        name.fill("Next edit")
        expect(page.locator("#save")).to_be_visible()
        assert len(reads) == len(writes) == 1
        assert reads[0].response().json()["active"]["spaces"][0]["label"] == "Wetlands"


def test_open_tabs_keep_capture_draft_and_refresh_navigation(managed):
    host, _, settings_page = managed
    with settings_page() as (page, _, writes):
        library = page.context.new_page()
        library.goto(page.url.removesuffix("account/settings") + "#quick-capture")
        dialog = library.locator("#quick-capture")
        title = dialog.get_by_label("Title")
        title.fill("Local draft")
        dialog.get_by_label("Content", exact=True).fill("Draft text")
        integrations = page.context.new_page()
        integrations.goto(page.url.removesuffix("settings") + "integrations")
        expect(integrations.locator("#open-capture")).to_be_visible()
        switch = page.locator("#features").get_by_label("Quick Capture")
        switch.uncheck()
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        expect(integrations.locator("#clip-state")).to_contain_text("Quick Capture is off")
        expect(integrations.locator("#open-capture")).to_be_hidden()
        expect(library.locator("aside [data-action=capture]")).to_be_hidden()
        expect(title).to_have_value("Local draft")
        with library.expect_response("**/api/capture") as refused:
            dialog.get_by_text("Save to Inbox").click()
        assert refused.value.status == 404
        expect(dialog.get_by_role("status")).to_contain_text("unavailable")
        assert not list((host.vault_path / "Inbox").rglob("*.md"))
        switch.check()
        page.locator("#save").click()
        expect(integrations.locator("#open-capture")).to_be_visible()
        expect(library.locator("aside [data-action=capture]")).to_be_visible()
        expect(title).to_have_value("Local draft")
        with library.expect_response("**/api/capture") as saved:
            dialog.get_by_text("Save to Inbox").click()
        assert saved.value.status == 200 and saved.value.json()["space_id"] == "default"
        assert len(list((host.vault_path / "Inbox").rglob("*.md"))) == 1
        assert [r.url.split("/")[-1] for r in writes] == ["preferences"] * 2


@pytest.fixture
def two_workspaces(settings_service, tmp_path):
    host, token, open_settings = settings_service
    with account_client(host, token) as client:
        original = import_config(client)["saved"]
        other = {**original["spaces"][0], "space_id": "other", "root": str(tmp_path / "other"),
                 "semantic_data_path": str(tmp_path / "other-index")}
        mounts = sorted([*original["mounts"], other["root"], other["semantic_data_path"]])
        change(client, "save", settings_edit(original, spaces=[*original["spaces"], other], mounts=mounts))
        change(client, "activate")
    return open_settings


def test_preference_discovery_preserves_diagnostic_selection(two_workspaces):
    with two_workspaces() as (page, _, _):
        page.goto(page.url + "#default")
        page.locator("#advanced > summary").click()
        scope = page.locator("#scope")
        scope.select_option("other")
        expect(page.locator("#service-status")).to_contain_text("other")
        page.route("**/api/spaces", unavailable, times=1)
        name = page.locator("#workspaces").get_by_label("Display name").first
        name.fill("First")
        page.locator("#save").click()
        expect(page.locator("#status")).to_contain_text("Could not check workspace access")
        name.fill("Second")
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        expect(scope).to_have_value("other")
        expect(page.locator("#service-status")).to_contain_text("other")
        expect(page.locator("#refresh")).to_be_enabled()


@pytest.mark.parametrize("width", [320, 1360])
def test_workspace_names_and_stable_selection(two_workspaces, width):
    with two_workspaces() as (page, _, writes):
        page.set_viewport_size({"width": width, "height": 800})
        names = page.locator("#workspaces").get_by_label("Display name")
        label = "Žltý <em>výskum</em> & " + "x" * 100
        for name in names.all():
            name.fill(label)
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Settings applied.")
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        page.goto(page.url.removesuffix("account/settings"))
        selector = page.locator("#scope")
        expect(selector.locator("option")).to_have_text(["Choose workspace", "default · " + label, "other · " + label])
        with page.expect_request("**/api/list") as listing:
            selector.select_option("other")
        assert listing.value.post_data_json["spaces"] == ["other"]
        expect(page.locator(".workspace-name")).to_have_text(label)
        expect(page.locator(".workspace-name em")).to_have_count(0)
        expect(page.locator(".doc")).to_have_count(1)
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        assert [r.url.split("/")[-1] for r in writes] == ["preferences"]


@pytest.mark.parametrize("reject", [False, True], ids=["activate", "replaced-vault"])
def test_settings_activation(managed, tmp_path, reject):
    config, original, settings_page = managed
    with settings_page() as (page, state, writes):
        assert state["active"] == original
        changes = page.locator("#changes")
        name = page.locator("#workspaces").get_by_label("Display name")
        capture = page.locator("#features").get_by_label("Quick Capture")
        expect(page.locator("#change-bar")).to_be_hidden()
        expect(capture).to_be_checked()
        name.fill("Discard this")
        page.get_by_role("button", name="Undo", exact=True).press("Enter")
        expect(name).to_have_value("")
        expect(page.locator("#change-bar")).to_be_hidden()
        assert not writes
        name.fill("Fieldwork")
        toggle_indexing(page)
        expect(changes).to_have_text("Changes apply on the next restart.")
        with page.expect_response("**/api/save") as first:
            page.locator("#save").evaluate("button => { button.click(); button.click(); }")
        expect(changes).to_have_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["save", "activate"]
        assert writes[1].post_data_json == {"serial": first.value.json()["serial"]}
        expect(page.locator("#activation button:visible")).to_have_count(0)
        capture.uncheck()
        with page.expect_response("**/api/save") as second:
            page.get_by_role("button", name="Save changes").press("Enter")
        expect(changes).to_have_text(RESTART)
        submitted = second.value.json()
        assert writes[-1].post_data_json == {"serial": submitted["serial"]}
        with page.expect_response("**/api/configuration?*") as response:
            page.reload()
        state = response.value.json()
        assert state["active"] == original and state["queued"]
        saved = state["saved"]
        assert saved == submitted["saved"]
        expect(changes).to_have_text(RESTART)
        expect(name).to_have_value("Fieldwork")
        expect(capture).not_to_be_checked()
        assert [r.url.split("/")[-1] for r in writes] == ["save", "activate"] * 2

    if reject:
        # A different directory at the same path must fail validation on startup.
        config.vault_path.rename(tmp_path / "original")
        config.vault_path.mkdir()
    with settings_page() as (page, state, writes):
        changes = page.locator("#changes")
        name = page.locator("#workspaces").get_by_label("Display name")
        capture = page.locator("#features").get_by_label("Quick Capture")
        assert not state["queued"]
        if reject:
            assert state["active"] == original and state["saved"] == saved
            assert state["error"] in {"invalid_storage_binding", "storage_identity_changed"}
            expect(changes).to_contain_text("Changes could not be applied")
            expect(changes).to_contain_text("Quick Capture off · Workspace settings")
            expect(name).to_have_value("Fieldwork")
            expect(page.get_by_role("button", name="Retry on next restart")).to_be_visible()
            page.locator("#advanced > summary").click()
            page.once("dialog", lambda dialog: dialog.accept())
            page.locator("#discard").click()
            expect(page.locator("#change-bar")).to_be_hidden()
            expect(name).to_have_value("")
            expect(capture).to_be_checked()
        else:
            assert state["active"] == saved and state["saved"] is None and not state["error"]
            expect(page.locator("#change-bar")).to_be_hidden()
            expect(name).to_have_value("Fieldwork")
            expect(capture).not_to_be_checked()
            page.locator("#advanced > summary").click()
            expect(page.locator("#recover")).to_be_visible()
            page.once("dialog", lambda dialog: dialog.accept())
            with page.expect_response("**/api/recover_configuration") as recovery:
                page.locator("#recover").click()
            assert not recovery.value.json()["queued"]
            expect(name).to_have_value("")
            expect(capture).to_be_checked()
            expect(changes).to_contain_text("not scheduled")
        expect(page.locator("main")).not_to_contain_text(re.compile("revision|history", re.I))


@pytest.mark.parametrize("lost", [False, True])
def test_recovery_with_changes_already_scheduled(managed, lost):
    _, _, settings_page = managed
    with settings_page() as (page, _, _):
        page.locator("#workspaces").get_by_label("Display name").fill("Active")
        toggle_indexing(page)
        page.locator("#save").click()
        expect(page.locator("#changes")).to_have_text(RESTART)

    with settings_page() as (page, state, writes):
        assert state["previous"]
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Queued")
        toggle_indexing(page)
        page.locator("#save").click()
        changes = page.locator("#changes")
        expect(changes).to_have_text(RESTART)
        page.locator("#advanced > summary").click()
        page.route("**/api/recover_configuration", lose_response if lost else unavailable, times=1)
        page.once("dialog", lambda dialog: dialog.accept())
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#recover").click()
        assert checked.value.json()["queued"] == (not lost)
        if lost:
            expect(changes).to_contain_text("Could not confirm")
            page.get_by_role("button", name="Load latest settings").click()
            expect(changes).to_contain_text("not scheduled")
            expect(name).to_have_value("")
        else:
            expect(changes).to_contain_text("Could not restore settings")
            expect(changes).to_contain_text("still scheduled")
            expect(name).to_have_value("Queued")
            expect(page.locator("#recover")).to_be_visible()
        expect(changes).not_to_contain_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["save", "activate", "recover_configuration"]


@pytest.mark.parametrize("pending", [False, True])
def test_permission_decision_limit(settings_service, tmp_path, pending):
    host, token, open_settings = settings_service
    with account_client(host, token) as client:
        prepare_machine(client, import_config(client)["saved"], tmp_path, [])
        for _ in range(128):
            change(client, "permissions", {"decision": "retain", "current": "", "grants": []})
    if pending:
        with account_client(host, token) as client:
            change(client, "save", settings_edit(
                view(client)["active"], hosts=["pending.example.test"], origins=["https://pending.example.test"],
            ))
    with open_settings() as (page, initial, writes):
        assert len(initial["decisions"]) == 128
        page.get_by_role("link", name="Integrations").click()
        if pending:
            assert initial["saved"] and not initial["queued"]
            expect(page.locator("#activate")).to_be_visible()
        page.locator("#advanced > summary").click()
        page.get_by_label("MCP / read_note", exact=True).check()
        page.locator("#approval-password").fill(PASSWORD)
        if not pending:
            page.route("**/api/configuration?*", lambda route: route.abort(), times=1)
            page.locator("#expand").click()
            expect(page.locator("#changes")).to_contain_text("Could not verify")
            expect(page.locator("#activate")).to_be_hidden()
        with page.expect_response("**/api/configuration?*") as checked:
            if pending:
                page.locator("#expand").click()
            else:
                page.get_by_role("button", name="Check again").click()
        assert checked.value.request.method == "GET"
        assert [r.url.split("/")[-1] for r in writes] == ["permissions"]
        assert writes[0].response().status == 409
        assert writes[0].response().json()["detail"] == "permission_decision_history_full"
        latest = checked.value.json()
        assert latest["serial"] == initial["serial"] and latest["decisions"] == initial["decisions"]
        assert latest["saved"] == initial["saved"] and not latest["queued"]
        expect(page.locator("#changes")).to_contain_text("No more access decisions can be saved.")
        expect(page.locator("main")).not_to_contain_text(re.compile("changed elsewhere|revision|history", re.I))
        expect(page.locator("#recheck")).to_be_hidden()
        expect(page.locator("#approval-password")).to_have_value("")
        if pending:
            expect(page.locator("#changes")).to_contain_text("Hosts · Origins")
            page.get_by_role("button", name="Apply on next restart").click()
            expect(page.locator("#changes")).to_have_text(RESTART)
            assert [r.url.split("/")[-1] for r in writes] == ["permissions", "activate"]
            assert writes[-1].post_data_json == {"serial": initial["serial"]}


@pytest.mark.parametrize("outcome", ["conflict", "lost", "failed", "no-detail"])
def test_permission_decision_readback(managed, outcome):
    _, _, settings_page = managed
    with settings_page(grants=[]) as (page, state, writes):
        settings_url = page.url
        page.get_by_role("link", name="Integrations").click()
        page.locator("#advanced > summary").click()
        page.get_by_label("MCP / read_note", exact=True).check()
        page.locator("#approval-password").fill(PASSWORD)
        if outcome == "conflict":
            other = page.context.new_page()
            other.goto(settings_url)
            other.locator("#workspaces").get_by_label("Display name").fill("Other tab")
            toggle_indexing(other)
            other.locator("#save").click()
            expect(other.locator("#changes")).to_have_text(RESTART)
        elif outcome == "no-detail":
            page.route("**/api/permissions", lambda route: route.fulfill(status=409), times=1)
        else:
            page.route("**/api/permissions", lose_response if outcome == "lost" else unavailable, times=1)
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#expand").click()
        latest = checked.value.json()
        changes = page.locator("#changes")
        if outcome == "conflict":
            assert writes[0].response().status == 409 and latest["queued"]
            assert writes[0].response().json()["detail"] == "configuration_changed"
            assert latest["decisions"] == state["decisions"]
            expect(changes).to_contain_text("changed elsewhere")
            expect(changes).to_contain_text("access decision was not saved")
            expect(page.locator("#expand")).to_be_disabled()
        elif outcome == "lost":
            assert latest["decisions"][-1]["decision"] == "expand"
            expect(changes).to_contain_text("Could not confirm")
        else:
            assert latest["serial"] == state["serial"]
            expect(changes).to_contain_text("Could not save the access decision")
            expect(changes).not_to_contain_text("changed elsewhere")
            expect(page.locator("#recheck")).to_be_hidden()
            expect(page.get_by_label("MCP / read_note", exact=True)).to_be_checked()
        expect(changes).not_to_contain_text(RESTART)
        expect(page.locator("#activate")).to_be_hidden()
        expect(page.locator("#approval-password")).to_have_value("")
        if outcome in ("conflict", "lost"):
            page.get_by_role("button", name="Load latest settings").click()
            expect(changes).to_contain_text(RESTART if outcome == "conflict" else "not scheduled")
            expect(page.locator("#grants :checked")).to_have_count(0)
        assert [r.url.split("/")[-1] for r in writes] == ["permissions"]


def unavailable(route):
    route.fulfill(status=503, json={"detail": "try_again"})


@pytest.mark.parametrize("failure", ["save-lost", "activate-lost", "activate-rejected", "offline"])
def test_interrupted_save(managed, failure):
    _, original, settings_page = managed
    with settings_page() as (page, _, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Wetlands")
        toggle_indexing(page)

        def interrupt(route):
            if failure.endswith("-lost"):
                assert route.fetch().ok  # committed, but the client never sees the reply
                route.abort()
            else:
                route.fulfill(status=503, json={"detail": "try_again"})

        stage = "save" if failure == "save-lost" else "activate"
        page.route("**/api/" + stage, interrupt, times=1)
        if failure == "offline":
            page.route("**/api/configuration?*", lambda route: route.abort(), times=2)
        page.locator("#save").click()
        changes = page.locator("#changes")
        if failure == "offline":
            expect(changes).to_contain_text("Could not verify")
            expect(page.locator("#activate")).to_be_hidden()
            expect(page.locator("#save")).to_be_hidden()
            expect(name).to_be_disabled()
            expect(changes).to_contain_text("Editing is paused")
            name.evaluate("field => field.focus()")
            page.keyboard.type("B")
            expect(name).to_have_value("Wetlands")
            retry = page.get_by_role("button", name="Check again")
            with page.expect_event("requestfailed", predicate=lambda req: "/configuration?" in req.url):
                retry.click()
            expect(page.locator("#management")).not_to_have_attribute("inert", "")
            expect(name).to_be_disabled()
            with page.expect_response("**/api/configuration?*") as retry_read:
                retry.press("Enter")
            assert retry_read.value.request.method == "GET"
            expect(name).to_be_enabled()
            name.fill("B")
            expect(page.locator("#save")).to_be_visible()
            page.locator("#undo").click()
        if failure != "activate-lost":
            expect(changes).to_contain_text("not scheduled")
            expect(name).to_have_value("Wetlands")
            expect(page.locator("#save")).to_be_hidden()
            assert len(writes) == (1 if stage == "save" else 2)
            with page.expect_response("**/api/configuration?*") as checked:
                page.locator("#activate").click()
            pending = checked.value.json()
            assert pending["active"] == original and not pending["queued"]
            assert pending["saved"]["spaces"][0]["label"] == "Wetlands"
        expect(changes).to_have_text(RESTART)
        assert len(writes) == (3 if failure in ("offline", "activate-rejected") else 2)
        with page.expect_response("**/api/configuration?*") as checked:
            page.reload()
        assert checked.value.json()["queued"] and checked.value.json()["active"] == original
        expect(changes).to_have_text(RESTART)


@pytest.mark.parametrize("stage", ["save", "activate"])
def test_stale_settings_keep_edits_and_never_schedule_another_save(managed, stage):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("My draft")
        toggle_indexing(page)

        def concurrent_save(route):
            newer = writes[0].post_data_json
            newer["serial"] = route.request.post_data_json["serial"]
            newer["spaces"][0]["label"] = "Another window"
            assert route.fetch(url=writes[0].url, post_data=newer).ok
            route.continue_()

        page.route("**/api/" + stage, concurrent_save, times=1)
        with page.expect_response("**/api/" + stage) as failed:
            page.locator("#save").click()
        assert failed.value.status == 409
        expect(page.locator("#changes")).to_contain_text("changed elsewhere")
        expect(name).to_have_value("My draft")
        expect(page.locator("#activate")).to_be_hidden()
        page.get_by_role("button", name="Load latest settings").click()
        expect(name).to_have_value("Another window")
        expect(page.locator("#changes")).to_contain_text("not scheduled")
        assert len(writes) == (1 if stage == "save" else 2)


def test_failed_save_keeps_the_form_for_retry(managed):
    _, _, settings_page = managed
    with settings_page() as (page, initial, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Wetlands")
        toggle_indexing(page)
        page.route("**/api/save", lambda route: route.abort(), times=1)
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#save").click()
        assert checked.value.json()["serial"] == initial["serial"]
        expect(page.locator("#status")).to_contain_text("not saved")
        expect(name).to_have_value("Wetlands")
        page.locator("#save").click()
        expect(page.locator("#changes")).to_have_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["save", "save", "activate"]


def test_access_change_requires_explicit_scheduling(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        page.get_by_label("MCP writes").uncheck()
        page.locator("#save").click()
        expect(page.locator("#changes")).to_have_text(RESTART)
        page.get_by_label("MCP writes").check()
        expect(page.locator("#changes")).to_contain_text("confirm all pending changes")
        page.locator("#save").click()
        expect(page.locator("#changes")).to_contain_text("not scheduled")
        with page.expect_response("**/api/configuration?*") as checked:
            page.reload()
        assert not checked.value.json()["queued"]
        expect(page.locator("#activate")).to_be_visible()
        assert [r.url.split("/")[-1] for r in writes] == ["save", "activate", "save"]


@pytest.mark.parametrize(("grants", "access"), [
    ([("rest", "semantic_retrieval")], "REST semantic search"),
    ([("mcp", "related_notes")], "MCP related_notes"),
    ([], None),
])
def test_index_restoring_machine_access(managed, grants, access):
    _, _, settings_page = managed
    with settings_page(grants=grants, disable_index=True) as (page, state, writes):
        active = state["active"]
        assert active["provisioned"] and active["mcp_rules_approved"]
        assert active["spaces"][0]["indexing"] == "disabled"
        changes = page.locator("#changes")
        page.get_by_label("Semantic index", exact=True).check()
        if access:
            expect(changes).to_contain_text(f"other · Restores {access}")
        with page.expect_response("**/api/save") as saved:
            page.locator("#save").click()
        assert saved.value.json()["saved"]["permissions"] == active["permissions"]
        if not access:
            expect(changes).to_have_text(RESTART)
            assert [r.url.split("/")[-1] for r in writes] == ["save", "activate"]
            return
        expect(changes).to_contain_text("not scheduled")
        expect(changes).to_contain_text(f"other · Restores {access}")
        assert [r.url.split("/")[-1] for r in writes] == ["save"]
        page.reload()
        expect(changes).to_contain_text(f"other · Restores {access}")
        page.locator("#workspaces").get_by_label("Display name").fill("Personal")
        with page.expect_response("**/api/save") as edited:
            page.locator("#save").click()
        expect(page.locator("#activate")).to_be_visible()
        expect(changes).to_contain_text(f"other · Restores {access}")
        assert [r.url.split("/")[-1] for r in writes] == ["save", "save"]
        page.locator("#activate").click()
        expect(changes).to_have_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["save", "save", "activate"]
        assert writes[-1].post_data_json == {"serial": edited.value.json()["serial"]}
        page.locator("#workspaces").get_by_label("Display name").fill("Fieldwork")
        page.locator("#save").click()
        expect(changes).to_have_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["save", "save", "activate", "save", "activate"]


def test_index_with_newly_scheduled_key(managed):
    _, _, settings_page = managed
    with settings_page() as (page, state, writes):
        active = state["active"]
        assert not active["external_keys"] and not active["provisioned"]
        assert active["spaces"][0]["indexing"] == "enabled"
        index = page.get_by_label("Semantic index", exact=True)
        changes = page.locator("#changes")
        index.uncheck()
        page.locator("#save").click()
        expect(changes).to_have_text(RESTART)
        page.get_by_role("link", name="Integrations").click()
        page.locator("#advanced > summary").click()
        page.locator("#hosts").fill("vaultbridge.example.test")
        page.locator("#origins").fill(ORIGIN)
        page.locator("#save").click()
        expect(page.locator("#activate")).to_be_visible()
        page.locator("#provisioning summary").click()
        page.locator("#current").fill(PASSWORD)
        page.locator("#provision").click()
        expect(page.locator("#key-result")).to_be_visible()
        with page.expect_response("**/api/activate") as approval:
            page.locator("#activate").click()
        queued = approval.value.json()["saved"]
        assert approval.value.json()["queued"] and queued["spaces"][0]["indexing"] == "disabled"
        assert queued["provisioned"] and queued["mcp_rules_approved"] and queued["features"]["mcp_http_enabled"]
        assert "semantic_retrieval" in queued["permissions"]["rest"]["default"]
        assert "related_notes" in queued["permissions"]["mcp_tools"]["default"]
        assert queued["permissions"] == active["permissions"]
        page.get_by_role("link", name="Settings").click()
        writes.clear()

        def check_access():
            expect(changes).to_contain_text("default · Restores REST semantic search")
            expect(changes).to_contain_text("default · Restores MCP related_notes")

        index.check()
        check_access()
        with page.expect_response("**/api/save") as saved:
            page.locator("#save").click()
        assert saved.value.json()["saved"]["permissions"] == queued["permissions"]
        expect(changes).to_contain_text("not scheduled")
        check_access()
        assert [r.url.split("/")[-1] for r in writes] == ["save"]
        page.reload()
        check_access()
        page.locator("#workspaces").get_by_label("Display name").fill("Personal")
        with page.expect_response("**/api/save") as edited:
            page.locator("#save").click()
        serial = edited.value.json()["serial"]
        expect(changes).to_contain_text("not scheduled")
        check_access()
        expect(page.locator("#activate")).to_be_hidden()
        page.locator("#changes").get_by_role("link", name="Integrations").click()
        page.locator("#key-saved").click()
        assert [r.url.split("/")[-1] for r in writes] == ["save", "save"]
        page.locator("#activate").click()
        expect(changes).to_have_text(RESTART)
        assert writes[-1].post_data_json == {"serial": serial}
        assert [r.url.split("/")[-1] for r in writes] == ["save", "save", "activate"]
        page.get_by_role("link", name="Settings").click()
        page.locator("#workspaces").get_by_label("Display name").fill("Fieldwork")
        expect(changes).to_have_text("Changes apply on the next restart.")
        page.locator("#save").click()
        expect(changes).to_have_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["save", "save", "activate", "save", "activate"]


@pytest.mark.parametrize(("extra", "summary"), [
    (None, "no operations"), ("read_notes", "writes allowed"), ("create_note", "writes allowed"),
])
def test_section_update_needs_effective_mcp_read(managed, extra, summary):
    _, _, settings_page = managed
    grants = [("mcp", "update_note_section")]
    if extra:
        grants.append(("mcp", extra))
    with settings_page(grants=grants) as (page, state, writes):
        permissions = state["active"]["permissions"]
        assert ("read_note" in permissions["mcp"]["other"]) == (extra == "read_notes")
        page.locator("#advanced > summary").click()
        page.locator("#policies").get_by_label("Read notes").uncheck()
        with page.expect_response("**/api/save") as saved:
            page.locator("#save").click()
        assert saved.value.json()["saved"]["permissions"] == permissions
        expect(page.locator("#activate")).to_be_visible()
        page.get_by_role("link", name="Integrations").click()
        rows = page.locator("#permission-summary p")
        expect(rows.nth(0)).to_have_text(f"Now REST no operations · MCP HTTP {summary}")
        pending = "writes allowed" if extra == "create_note" else "no operations"
        expect(rows.nth(1)).to_have_text(f"Pending REST no operations · MCP HTTP {pending}")
        tools = page.locator("#machine-permissions p").filter(has_text="MCP tools")
        if extra == "read_notes":
            expect(tools.first).to_contain_text("update_note_section")
        else:
            expect(tools.first).not_to_contain_text("update_note_section")
        expect(tools.last).not_to_contain_text("update_note_section")
        if extra == "create_note":
            expect(tools.last).to_contain_text("create_note")
        assert len(writes) == 1


@pytest.mark.parametrize(("wiki", "extra", "now", "pending"), [
    (False, None, "None", "None"),
    (True, None, "Relationships", "None"),
    (False, "knowledge_query", "Knowledge Query, Relationships (Markdown via Knowledge Query)", "None"),
    (False, "read_note", "Read notes", "Read notes"),
])
def test_rest_relationship_access(settings_service, wiki, extra, now, pending):
    host, token, open_settings = settings_service
    space = {
        "space_id": "default", "root": str(host.vault_path), "semantic_data_path": str(host.semantic_data_path),
        "read": "allow", "write": "deny", "indexing": "disabled",
        "dialects": ["markdown_link", "obsidian_wikilink"] if wiki else ["markdown_link"],
        "capabilities": ["relationships", extra] if extra else ["relationships"],
    }
    config = json.dumps({"version": 1, "spaces": [space]})
    source = host.model_copy(update={"knowledge_spaces_json": config}).parse_space_configuration()
    (host.vault_path / "Source.md").write_text("Source [note](Note.md)", encoding="utf-8")
    with account_client(source, token) as client:
        imported = import_config(client)["saved"]
        change(client, "save", settings_edit(imported, hosts=["vaultbridge.example.test"], origins=[ORIGIN]))
        key = change(client, "provision", {"current": PASSWORD})["machine_key"]
        change(client, "activate")
    with account_client(host, token) as client:
        client.headers["Authorization"] = f"Bearer {key}"
        for endpoint in ("links", "backlinks"):
            for scope in ({}, {"space": "default"}):
                result = client.get("/api/v1/notes/" + endpoint, params={"path": "Note.md", **scope})
                assert result.status_code == (200 if wiki else 409)
                if not wiki:
                    assert result.json() == {"detail": "capability_unavailable"}
        query = client.post("/api/v1/knowledge/query", json={
            "spaces": ["default"], "literal_text": "Source", "relationships": [{
                "direction": "outgoing", "origin": "markdown_link", "other": {"space_id": "default", "path": "Note.md"},
            }],
        })
        if extra == "knowledge_query":
            assert query.status_code == 200 and query.json()["items"][0]["identity"]["path"] == "Source.md"
        else:
            assert query.status_code == 409
    with open_settings() as (page, state, writes):
        grants = state["active"]["permissions"]
        assert grants["rest"]["default"] == sorted(space["capabilities"])
        assert grants["rest_dialects"]["default"] == space["dialects"]
        page.locator("#advanced > summary").click()
        policies = page.locator("#policies")
        policies.get_by_label("Obsidian links").set_checked(not wiki)
        if not wiki:
            # Changing workspace policy alone cannot expand the retained REST grants.
            policies.get_by_label("Knowledge Query").set_checked(extra != "knowledge_query")
        with page.expect_response("**/api/save") as saved:
            page.locator("#save").click()
        assert saved.value.json()["saved"]["permissions"] == grants
        expect(page.locator("#activate")).to_be_visible()
        page.get_by_role("link", name="Integrations").click()
        rows = page.locator("#permission-summary p")
        for row, title, operations in [(rows.first, "Now", now), (rows.last, "Pending", pending)]:
            access = "no operations" if operations == "None" else "read only"
            expect(row).to_have_text(f"{title} REST {access} · MCP HTTP {access}")
        page.locator("#advanced > summary").click()
        details = page.locator("#machine-permissions p")
        expect(details.locator('strong:text-is("REST") + span')).to_have_text([now, pending])
        inactive = details.filter(has_text="REST grants not in use")
        expect(inactive.last).to_contain_text("Relationships")
        expect(inactive).to_have_count(1 if "Relationships" in now else 2)
        assert [r.url.split("/")[-1] for r in writes] == ["save"]


def test_settings_error_keeps_account_recovery_available(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        page.route("**/api/configuration?*", lambda route: route.fulfill(
            status=503, json={"detail": "unknown_revision_error"},
        ))
        page.goto(page.url + "?upgrade")
        expect(page.locator("#status")).to_have_text("Could not confirm the request.")
        expect(page.locator("#management")).to_be_hidden()
        page.get_by_role("link", name="Open administrator account").click()
        expect(page.locator("#account")).to_be_visible()
        assert not writes


def lose_response(route):
    assert route.fetch().ok
    route.abort()


def test_missing_key_requires_replacement_or_explicit_confirmation(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        page.get_by_role("link", name="Integrations").click()
        page.set_viewport_size({"width": 320, "height": 780})
        page.locator("#provisioning summary").click()
        page.locator("#current").fill(PASSWORD)
        page.route("**/api/provision", lose_response, times=1)
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#provision").click()
        assert checked.value.json()["saved"]["provisioned"] and not checked.value.json()["queued"]
        expect(page.locator("#changes")).to_contain_text("key was not received")
        expect(page.locator("#activate")).to_be_hidden()
        expect(page.locator("#key-result")).to_be_hidden()
        expect(page.locator("#current")).to_have_value("")
        replace = page.get_by_role("button", name="Replace key", exact=True)
        expect(replace).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth") == 320
        page.locator("#current").fill(PASSWORD)
        replace.click()
        expect(page.locator("#key-result")).to_be_visible()
        assert page.locator("#key").evaluate("""input => input.value.length === 43 &&
            !JSON.stringify([localStorage, sessionStorage]).includes(input.value)""")
        expect(page.locator("#activate")).to_be_visible()
        page.reload()
        expect(replace).to_be_visible()
        expect(page.locator("#activate")).to_be_hidden()
        expect(page.locator("#key")).to_have_value("")
        page.get_by_role("button", name="Open navigation").click()
        page.get_by_role("link", name="Settings").click()
        expect(page.locator("#changes")).to_contain_text("key")
        expect(page.locator("#activate")).to_be_hidden()
        page.locator("#workspaces").get_by_label("Display name").fill("Personal")
        page.locator("#save").click()
        expect(page.locator("#changes")).to_contain_text("key")
        expect(page.locator("#activate")).to_be_hidden()
        assert [r.url.split("/")[-1] for r in writes] == ["provision", "provision", "save"]
        page.locator("#changes").get_by_role("link", name="Integrations").click()
        page.get_by_role("button", name="I saved the key").press("Enter")
        assert len(writes) == 3
        page.locator("#activate").click()
        expect(page.locator("#changes")).to_have_text(RESTART)
        assert len(writes) == 4

    with settings_page() as (page, state, writes):
        assert state["active"]["provisioned"]
        page.get_by_role("link", name="Integrations").click()
        page.locator("#provisioning summary").click()
        expect(page.locator("#provision")).to_be_hidden()
        expect(page.locator("#change-bar")).to_be_hidden()
        assert not writes


@pytest.mark.parametrize("queued", [True, False])
def test_provision_conflict_requires_review(managed, queued):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        page.get_by_role("link", name="Integrations").click()
        page.locator("#provisioning summary").click()
        if not queued:
            # An acknowledgement in this tab belongs only to the earlier key.
            page.locator("#current").fill(PASSWORD)
            page.locator("#provision").click()
            expect(page.locator("#key-result")).to_be_visible()
            page.reload()
            page.locator("#key-saved").click()
            expect(page.locator("#activate")).to_be_visible()
            writes.clear()
        other = page.context.new_page()
        other.goto(page.url)
        if queued:
            other.locator("#provisioning summary").click()
        other.locator("#current").fill(PASSWORD)
        other.locator("#provision").click()
        expect(other.locator("#key-result")).to_be_visible()
        if queued:
            other.locator("#activate").click()
            expect(other.locator("#changes")).to_have_text(RESTART)
        page.locator("#current").fill(PASSWORD)
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#provision").click()
        assert writes[0].response().status == 409
        assert writes[0].response().json()["detail"] == "configuration_changed"
        assert checked.value.ok and checked.value.request.method == "GET"
        latest = checked.value.json()
        assert latest["saved"]["provisioned"] and latest["queued"] is queued
        changes = page.locator("#changes")
        expect(changes).to_contain_text("changed elsewhere")
        expect(changes).to_contain_text("review")
        expect(changes).not_to_contain_text(RESTART)
        expect(page.locator("#provision")).to_be_disabled()
        expect(page.locator("#key-result")).to_be_hidden()
        expect(page.locator("#key-saved")).to_be_hidden()
        expect(page.locator("#activate")).to_be_hidden()
        with page.expect_response("**/api/configuration?*") as read:
            page.get_by_role("button", name="Load latest settings").click()
        assert read.value.request.method == "GET" and read.value.json() == latest
        if queued:
            expect(changes).to_have_text(RESTART)
        else:
            expect(page.locator("#key-saved")).to_be_visible()
        expect(page.locator("#activate")).to_be_hidden()
        assert [r.url.split("/")[-1] for r in writes] == ["provision"]


@pytest.mark.parametrize(("status", "message"), [
    (401, "Check your administrator password"), (422, "Enter the current administrator password"), (429, "Busy"),
])
def test_failed_replacement_requires_new_confirmation(managed, status, message):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        page.get_by_role("link", name="Integrations").click()
        page.locator("#provisioning summary").click()
        page.locator("#current").fill(PASSWORD)
        page.locator("#provision").click()
        expect(page.locator("#key-result")).to_be_visible()
        expect(page.locator("#activate")).to_be_visible()
        if status == 429:
            page.route("**/api/provision", lambda route: route.fulfill(status=429, json={"detail": "try_again"}))
        page.locator("#current").fill("" if status == 422 else "incorrect")
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#provision").click()
        expect(page.locator("#status")).to_contain_text(message)
        assert writes[-1].response().status == status
        expect(page.locator("#key-result")).to_be_hidden()
        expect(page.locator("#key")).to_have_value("")
        expect(page.locator("#activate")).to_be_hidden()
        expect(page.locator("#key-saved")).to_be_visible()
        assert checked.value.request.method == "GET"
        latest = checked.value.json()
        assert latest["serial"] == writes[-1].post_data_json["serial"] and latest["saved"]["provisioned"]
        page.locator("#activate").evaluate("button => button.click()")
        page.locator("#key-saved").click()
        expect(page.locator("#activate")).to_be_visible()
        assert [r.url.split("/")[-1] for r in writes] == ["provision", "provision"]
        page.locator("#activate").click()
        expect(page.locator("#changes")).to_have_text(RESTART)
        assert [r.url.split("/")[-1] for r in writes] == ["provision", "provision", "activate"]
        assert writes[-1].post_data_json == {"serial": latest["serial"]}


@pytest.mark.parametrize("status", [503, 409])
def test_failed_replacement_preserves_pending_key(managed, status):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        page.get_by_role("link", name="Integrations").click()
        page.locator("#provisioning summary").click()
        page.locator("#current").fill(PASSWORD)
        page.locator("#provision").click()
        expect(page.locator("#key-result")).to_be_visible()
        with page.expect_response("**/api/configuration?*") as pending:
            page.reload()
        expect(page.locator("#key-saved")).to_be_visible()
        if status == 409:
            page.route("**/api/provision", lambda route: route.fulfill(
                status=409, json={"detail": "machine_key_source_already_set"},
            ), times=1)
        else:
            page.route("**/api/provision", unavailable, times=1)
        page.locator("#current").fill(PASSWORD)
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#provision").click()
        assert checked.value.json() == pending.value.json()
        assert writes[-1].response().status == status
        if status == 409:
            expect(page.locator("#status")).to_contain_text("already configured")
        else:
            expect(page.locator("#status")).to_contain_text("Could not generate")
        expect(page.locator("#changes")).not_to_contain_text("changed elsewhere")
        expect(page.locator("#key-saved")).to_be_visible()
        expect(page.locator("#activate")).to_be_hidden()
        page.locator("#key-saved").click()
        expect(page.locator("#activate")).to_be_visible()
        assert [r.url.split("/")[-1] for r in writes] == ["provision", "provision"]


def test_activation_conflict_with_another_tabs_queued_settings(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("My settings")
        page.locator("#workspaces").get_by_label("Write").select_option("deny")
        with page.expect_response("**/api/save") as saved:
            page.locator("#save").click()
        expect(page.locator("#activate")).to_be_visible()
        other = page.context.new_page()
        other.goto(page.url)
        other.locator("#workspaces").get_by_label("Display name").fill("Other tab")

        def intervene(route):
            other.locator("#save").click()
            other.locator("#activate").click()
            expect(other.locator("#changes")).to_have_text(RESTART)
            route.continue_()

        page.route("**/api/activate", intervene, times=1)
        with page.expect_response("**/api/activate") as failed:
            page.locator("#activate").click()
        assert failed.value.status == 409
        expect(page.locator("#changes")).to_contain_text("changed elsewhere")
        assert writes[-1].post_data_json == {"serial": saved.value.json()["serial"]}
        expect(name).to_have_value("My settings")
        expect(page.locator("#activate")).to_be_hidden()
        page.get_by_role("button", name="Load latest settings").click()
        expect(page.locator("#changes")).to_have_text(RESTART)
        expect(name).to_have_value("Other tab")
        assert len(writes) == 2


def test_lost_activation_cannot_claim_a_newer_save_with_identical_values(managed):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        def replace(route):
            queued = route.fetch().json()
            data = {**writes[0].post_data_json, "serial": queued["serial"]}
            newer = route.fetch(url=writes[0].url, post_data=data).json()
            assert newer["saved"]["number"] != queued["saved"]["number"]
            assert route.fetch(post_data={"serial": newer["serial"]}).json()["queued"]
            route.abort()

        page.route("**/api/activate", replace, times=1)
        page.locator("#workspaces").get_by_label("Display name").fill("Wetlands")
        toggle_indexing(page)
        page.locator("#save").click()
        expect(page.locator("#changes")).to_contain_text("changed elsewhere")
        expect(page.locator("#activate")).to_be_hidden()
        assert len(writes) == 2


@pytest.mark.parametrize("outcome", ["failed", "lost", "unknown", "replaced"])
def test_discard_outcome(managed, outcome):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        name = page.locator("#workspaces").get_by_label("Display name")
        name.fill("Pending")
        toggle_indexing(page)
        page.locator("#save").click()
        changes = page.locator("#changes")
        expect(changes).to_have_text(RESTART)
        page.locator("#advanced > summary").click()

        def interrupt(route):
            if outcome == "lost":
                return lose_response(route)
            if outcome == "replaced":
                newer = writes[0].post_data_json
                newer["serial"] = route.request.post_data_json["serial"]
                newer["spaces"][0]["label"] = "Newer"
                assert route.fetch(url=writes[0].url, post_data=newer).ok
            route.fulfill(status=503, json={"detail": "try_again"})

        page.route("**/api/discard", interrupt, times=1)
        if outcome == "unknown":
            page.route("**/api/configuration?*", lambda route: route.abort(), times=1)
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#discard").click()
        if outcome == "unknown":
            expect(changes).to_contain_text("Could not verify")
            expect(page.locator("#discard")).to_be_hidden()
            page.get_by_role("button", name="Check again").click()
        if outcome == "lost":
            expect(page.locator("#change-bar")).to_be_hidden()
            expect(name).to_have_value("")
        elif outcome == "replaced":
            expect(changes).to_contain_text("changed elsewhere")
            expect(page.locator("#discard")).to_be_hidden()
            page.get_by_role("button", name="Load latest settings").click()
            expect(name).to_have_value("Newer")
        else:
            expect(changes).to_contain_text("Could not discard")
            expect(changes).to_contain_text("still scheduled")
            expect(changes).not_to_contain_text(RESTART)
            expect(name).to_have_value("Pending")
            expect(page.locator("#discard")).to_be_visible()
        assert [r.url.split("/")[-1] for r in writes] == ["save", "activate", "discard"]


@pytest.mark.parametrize("outcome", ["lost", "mismatch", "remove"])
def test_lost_workspace_save_and_permission_target(managed, tmp_path, outcome):
    _, _, settings_page = managed
    with settings_page() as (page, _, writes):
        expect(page.locator("#workspaces legend")).to_have_count(0)
        page.locator("#advanced > summary").click()
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="Detach from draft").click()
        replace = outcome != "remove"
        if replace:
            page.locator("#attachment summary").click()
            form = page.locator("#attach")
            form.get_by_label("New workspace ID").fill("other")
            form.get_by_label("Vault directory").select_option(str(tmp_path / "other"))
            form.get_by_label("Semantic storage directory").select_option(str(tmp_path / "other-index"))
            form.get_by_role("button", name="Add to draft").click()

        def check_workspace_changes():
            changes = page.locator("#changes")
            expect(changes).to_contain_text("Remove default")
            expect(changes).to_contain_text("Successful activation permanently retires")
            if replace:
                expect(changes).to_contain_text("Add other")
                expect(page.locator("#workspaces legend")).to_contain_text("other")
            else:
                expect(changes).not_to_contain_text("Add ")
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")

        check_workspace_changes()

        def save(route):
            data = route.request.post_data_json
            if outcome == "mismatch":
                data["spaces"][0]["capabilities"].remove("read_note")
            assert route.fetch(post_data=data).ok
            route.abort()

        page.route("**/api/save", save)
        with page.expect_response("**/api/configuration?*") as checked:
            page.locator("#save").click()
        state = checked.value.json()
        assert not state["queued"]
        assert [s["space_id"] for s in state["saved"]["spaces"]] == (["other"] if replace else [])
        if outcome == "mismatch":
            expect(page.locator("#changes")).to_contain_text("changed elsewhere")
            expect(page.locator("#policies").get_by_label("Read notes")).to_be_checked()
            expect(page.locator("#activate")).to_be_hidden()
            return
        expect(page.locator("#changes")).to_contain_text("not scheduled")
        expect(page.locator("#activate")).to_be_visible()
        check_workspace_changes()
        page.set_viewport_size({"width": 320, "height": 780})
        page.reload()
        expect(page.locator("#activate")).to_be_visible()
        check_workspace_changes()
        assert len(writes) == 1
        if not replace:
            return
        page.get_by_role("button", name="Open navigation").click()
        page.get_by_role("link", name="Integrations").click()
        summary = page.locator("#permission-summary")
        expect(summary).to_contain_text("Now · default")
        expect(summary).to_contain_text("Pending · other")
        page.locator("#advanced > summary").click()
        grants = page.locator("#grants")
        expect(grants.get_by_role("checkbox", name="other / MCP / read_note", exact=True)).to_be_visible()
        assert all(label.startswith("other / ") for label in grants.locator("label").all_inner_texts())
        expect(grants.locator(":checked")).to_have_count(0)
        assert page.evaluate("document.documentElement.scrollWidth") == 320
        assert len(writes) == 1
