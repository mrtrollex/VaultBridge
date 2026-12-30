"""Exercise the actual TLS administrator shell with a disposable vault."""
import os
from contextlib import ExitStack
from pathlib import Path

from playwright.sync_api import expect

from app.core.config import Settings
from app.main import create_app
from app.services.account_state import AccountStore
from tests.e2e.named_server import certificate, serve
from tests.storage_confirmation import confirmed_settings
from tests.test_local_account import PASSWORD, USER, claim
from tests.test_public_space_composition import (
    backend,  # noqa: F401
    policy,
)
from tests.test_public_space_composition import settings as named_settings


def test_library(new_context, tmp_path, backend):  # noqa: F811
    vault = tmp_path / "vault"
    for name in ("vault", "index", "state", "guard"):
        (tmp_path / name).mkdir()
    for name in ("Fieldwork", "Photography", "Projects", "Inbox/Captures"):
        (vault / name).mkdir(parents=True)
    for name in ("Photography/Metering for snow", "Photography/Contact sheet workflow",
                 "Projects/A walking map", "Fieldwork/Field kit", "Inbox/Captures/North trail access"):
        (vault / (name + ".md")).write_text("# " + name.split("/")[-1] + "\n\nCompare the light.", encoding="utf-8")
    (vault / "Fieldwork/Ridge.md").write_text(
        "# Winter light on the ridge\n\nThe eastern trail follows the river into the valley.\n\n"
        "## Before sunrise\n\n> Watch the shadows on the opposite slope.\n\n"
        "- Pack the tripod\n- Check the light\n\n"
        "```text\nISO 100    f/8    1/30 s\n```\n\n"
        "| Lens | Frame |\n| --- | --- |\n| 35 mm | Valley |\n\n"
        "[Metering](../Photography/Metering%20for%20snow.md) [[Field kit]]\n"
        "[Example](https://example.org/) [unsafe](javascript:alert) [escape](../../Escape.md)\n"
        "![image](https://example.org/a.png)<img src=x onerror=alert(1)>", encoding="utf-8")
    os.utime(vault / "Fieldwork/Ridge.md", (1900000000, 1900000000))
    cert, key = certificate(tmp_path)
    prefix = "/proxy"

    def app_for_port(port):
        settings = confirmed_settings(Settings(
            vault_path=vault, semantic_data_path=tmp_path / "index", semantic_model="e6-test",
            app_state_path=tmp_path / "state", app_state_guard_path=tmp_path / "guard",
            dashboard_quick_capture_enabled=True, account_https_origin=f"https://127.0.0.1:{port}",
        ), tmp_path / "storage.json")
        store = AccountStore(settings)
        claim(store, store.issue_proof("fresh"))
        app = create_app(settings=settings)

        async def route(scope, receive, send):
            if scope["type"] == "http":
                scope = {**scope, "root_path": prefix}
            await app(scope, receive, send)
        return route

    with serve(None, cert, key, app_for_port=app_for_port) as port, ExitStack() as cleanup:
        url = f"https://127.0.0.1:{port}{prefix}/ui/"
        context = new_context(ignore_https_errors=True, viewport={"width": 1360, "height": 900}, color_scheme="light")
        cleanup.callback(context.close)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(type(error).__name__))
        page.on("request", lambda r: errors.append("remote") if "example.org" in r.url else None)

        def shot(name):
            if output := os.getenv("VB161E_SCREENSHOTS"):
                page.screenshot(path=Path(output) / (name + ".png"), animations="disabled")

        def click(name):
            page.get_by_role("button", name=name, exact=True).first.click()

        page.goto(url)
        page.locator("#login [name=username]").fill(USER)
        page.locator("#login [name=password]").fill(PASSWORD)
        click("Sign in")
        expect(page.locator(".doc")).to_have_count(6)
        expect(page.locator("#scope")).to_be_hidden()
        expect(page.locator("header")).not_to_contain_text("default")
        expect(page.locator("header, aside").get_by_text("Account", exact=True)).to_have_count(0)
        shot("home")
        page.set_viewport_size({"width": 320, "height": 740})
        shot("mobile-home")
        page.set_viewport_size({"width": 1360, "height": 900})
        page.get_by_role("searchbox").fill("light")
        page.get_by_role("searchbox").press("Enter")
        expect(page.locator(".result").first).to_be_visible()
        expect(page.locator(".result").first).not_to_contain_text("default /")
        click("Home")
        page.locator(".doc").filter(has_text="Ridge").click()
        expect(page.locator("article h1")).to_have_text("Winter light on the ridge")
        expect(page.locator("article .meta")).to_have_text("Fieldwork/Ridge.md")
        click("Notes")
        expect(page.locator("article table")).to_be_visible()
        expect(page.locator("article img, article script")).to_have_count(0)
        expect(page.locator("article a")).to_have_count(1)
        expect(page.locator("article a")).to_have_attribute("rel", "noopener noreferrer")
        expect(page.locator("article .text")).to_have_count(2)
        click("Dark theme")
        shot("reader")
        click("Metering")
        expect(page.locator("article h1")).to_have_text("Metering for snow")
        click("Relationships")
        expect(page.get_by_text("Backlinks")).to_be_visible()
        page.keyboard.press("/")
        field = page.get_by_role("searchbox")
        expect(field).to_be_focused()
        field.fill("light")
        field.press("Enter")
        expect(page.locator(".result").first).to_be_visible()
        shot("search")
        click("Semantic")
        page.get_by_label("Minimum score").fill("0.4")
        with page.expect_request("**/api/related") as semantic:
            field.press("Enter")
        assert semantic.value.post_data_json["min_score"] == 0.4
        click("Query")
        field.press("Enter")
        expect(page.locator(".result").first).to_be_visible()
        field.fill("no-such-note-000")
        field.press("Enter")
        expect(page.get_by_text("No results")).to_be_visible()
        def partial(route):
            response = route.fetch()
            payload = response.json()
            payload["state"] = "partial"
            payload["coverage"][0].update(state="partial", reasons=["discovery_limit"])
            route.fulfill(response=response, json=payload)

        page.route("**/api/query", partial)
        field.fill("light")
        field.press("Enter")
        expect(page.get_by_text("Discovery limit reached", exact=False)).to_be_visible()
        expect(page.locator("main details")).not_to_contain_text("default")
        page.unroute("**/api/query")
        page.route("**/api/related", lambda route: route.fulfill(status=503, json={"detail": "semantic_unavailable"}))
        click("Semantic")
        field.press("Enter")
        expect(page.get_by_text("Semantic search unavailable", exact=False)).to_be_visible()
        click("Hygiene")
        click("Scan workspace")
        expect(page.get_by_text("Scan summary")).to_be_visible()
        settings = page.get_by_role("link", name="Settings", exact=True)
        settings.focus()
        page.keyboard.press("Enter")
        expect(page).to_have_url(url + "account/settings")
        expect(page.locator("#preview")).to_contain_text("Mount allowlist")
        expect(page.locator("nav [aria-current=page]")).to_have_text("Settings")
        expect(page.locator("aside [data-action=theme]")).to_have_text("Light theme")
        page.locator("#advanced summary").first.click()
        expect(page.locator("#index-status")).to_contain_text("Semantic index")
        expect(page.get_by_text("Service", exact=True)).to_be_visible()
        shot("settings")
        page.get_by_role("link", name="Integrations").click()
        expect(page).to_have_url(url + "account/integrations")
        expect(page.locator("nav [aria-current=page]")).to_have_text("Integrations")
        expect(page.get_by_text(url.removesuffix("ui/") + "mcp")).to_be_visible()
        expect(page.locator("#rest-url code")).to_have_text(url.removesuffix("ui/") + "api/v1")
        expect(page.locator("#clip-url code")).to_have_text(url)
        expect(page.get_by_role("link", name="Open Quick Capture")).to_have_attribute("href", "../#quick-capture")
        shot("integrations")
        page.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error('denied'); }; }")
        page.get_by_role("button", name="Copy MCP URL").press("Enter")
        expect(page.locator("#mcp-url")).to_contain_text("URL selected")
        assert page.evaluate("getSelection().toString()") == url.removesuffix("ui/") + "mcp"
        click("Light theme")
        page.get_by_role("link", name="Home").click()
        expect(page.locator(".doc")).to_have_count(6)
        expect(page.locator("aside [data-action=theme]")).to_have_text("Dark theme")
        page.locator("aside [data-action=capture]").focus()
        page.keyboard.press("c")
        dialog = page.locator("#quick-capture")
        expect(dialog).to_be_visible()
        expect(dialog.locator(".destination")).to_have_text("Inbox/Captures")
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        expect(page.locator("aside [data-action=capture]")).to_be_focused()
        page.goto(url + "#quick-capture")
        expect(dialog).to_be_visible()
        dialog.locator("summary").click()
        dialog.locator("#capture-clip").evaluate("""node => {
          const data = new DataTransfer();
          data.setData("text/plain", JSON.stringify({version:"vaultbridge-clip/1", title:"Trail map",
            source:"https://example.org/", content:"Check the winter timetable."}));
          node.dispatchEvent(new ClipboardEvent("paste",{clipboardData:data}));
        }""")
        expect(dialog.get_by_label("Title")).to_have_value("Trail map")
        dialog.locator("summary").click()
        shot("capture")
        click("Save to Inbox")
        expect(dialog.get_by_role("status")).to_contain_text("Saved to Inbox.")
        page.keyboard.press("Escape")
        click("Inbox")
        saved, = [file for file in (vault / "Inbox/Captures").glob("*.md") if file.stem != "North trail access"]
        page.locator(".result").filter(has_text=saved.name).click()
        expect(page.locator("article h1")).to_have_text("Trail map")
        page.set_viewport_size({"width": 320, "height": 740})
        for view in ("Home", "Search", "Relationships", "Hygiene", "Integrations", "Settings", "Inbox"):
            click("Open navigation")
            manage = view in {"Integrations", "Settings"}
            page.locator("nav").get_by_role("link" if manage else "button", name=view, exact=True).click()
            expect(page.locator("main h1")).to_have_text(view)
            if manage:
                expect(page.locator("#preview")).to_contain_text("Mount allowlist")
                shot("mobile-" + view.lower())
                page.get_by_role("button", name="Open navigation").press("Enter")
                drawer = page.get_by_role("dialog", name="Navigation")
                expect(drawer.locator("nav [aria-current=page]")).to_have_text(view)
                expect(drawer.get_by_text("Account", exact=True)).to_have_count(0)
                expect(drawer.get_by_role("button", name="Dark theme")).to_be_visible()
                if view == "Settings":
                    drawer.get_by_role("link", name="Search").press("Enter")
                    expect(page).to_have_url(url + "#search")
                    expect(page.get_by_role("searchbox")).to_be_visible()
                    page.go_back()
                    expect(page).to_have_url(url + "account/settings")
                else:
                    page.keyboard.press("Escape")
                    expect(page.get_by_role("button", name="Open navigation")).to_be_focused()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), view
            if manage:
                page.go_back()
                expect(page).to_have_url(url)
        click("Open navigation")
        shot("menu")
        click("Notes")
        page.locator(".entry").first.click()
        expect(page.locator("article h1").first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        shot("mobile-reader")
        click("Quick Capture")
        expect(dialog).to_be_visible()
        assert dialog.evaluate("node => node.scrollWidth <= node.clientWidth")
        shot("mobile-capture")
        dialog.get_by_label("Title").fill("Oversized draft")
        body = dialog.get_by_label("Content", exact=True)
        calls = []
        page.on("request", lambda r: calls.append(r.url) if r.url.endswith("/api/capture") else None)
        for size, detail in ((524289, "request_too_large"), (65537, "size_limit")):
            body.evaluate("(node, size) => node.value = 'a'.repeat(size)", size)
            with page.expect_response("**/api/capture") as saved_response:
                click("Save to Inbox")
            assert saved_response.value.status == 413
            assert saved_response.value.json() == {"detail": detail}
            expect(dialog.get_by_role("status")).to_contain_text("exceeds")
            expect(dialog.get_by_text("Save to Inbox")).to_be_enabled()
            expect(dialog.get_by_label("Title")).to_have_value("Oversized draft")
            assert body.evaluate("node => node.value.length") == size
        body.fill("Edited draft")
        click("Save to Inbox")
        expect(dialog.get_by_role("status")).to_contain_text("Saved to Inbox.")
        assert len(calls) == 3
        dialog.get_by_label("Title").fill("Unknown outcome")
        dialog.get_by_label("Content", exact=True).fill("One submission")
        page.route("**/api/capture", lambda route: route.fulfill(status=503, json={"detail": "commit_unknown"}))
        click("Save to Inbox")
        expect(dialog.get_by_role("status")).to_contain_text("Save outcome unknown")
        expect(dialog.get_by_text("Save to Inbox")).to_be_disabled()
        assert len(calls) == 4
        page.keyboard.press("Escape")
        page.goto(url + "account/")
        second = context.new_page()
        second.goto(url + "account/")
        click_logout = second.get_by_role("button", name="Sign out", exact=True)
        click_logout.click()
        expect(second.locator("#login")).to_be_visible()
        page.bring_to_front()
        page.go_back()
        expect(page.locator("article")).to_have_count(0)
        expect(page.locator("#login")).to_be_visible()
        assert not errors


def test_settings_index_status(new_context, tmp_path, backend):  # noqa: F811
    for folder in ("vault", "data/index", "data/state", "data/guard"):
        (tmp_path / folder).mkdir(parents=True)
    for name in ("Transit", "Orchard", "Meadow"):
        (tmp_path / "vault" / (name + ".md")).write_text("# " + name, encoding="utf-8")
    app = None

    def app_for_port(port):
        nonlocal app
        settings = confirmed_settings(Settings(
            vault_path=tmp_path / "vault", semantic_data_path=tmp_path / "data/index", semantic_model="e6-test",
            app_state_path=tmp_path / "data/state", app_state_guard_path=tmp_path / "data/guard",
            account_https_origin=f"https://127.0.0.1:{port}",
        ), tmp_path / "data/storage.json")
        store = AccountStore(settings)
        claim(store, store.issue_proof("fresh"))
        app = create_app(settings=settings)
        return app

    with serve(None, *certificate(tmp_path), app_for_port=app_for_port) as port, ExitStack() as cleanup:
        app.state.space_runtime.scheduler.wait(20)
        context = new_context(ignore_https_errors=True)
        cleanup.callback(context.close)
        page = context.new_page()
        page.goto(f"https://127.0.0.1:{port}/ui/")
        page.locator("#login [name=username]").fill(USER)
        page.locator("#login [name=password]").fill(PASSWORD)
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.locator(".doc")).to_have_count(3)
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        expect(page.get_by_text("Quick Capture is off.", exact=False)).to_be_visible()
        page.keyboard.press("c")
        expect(page.locator("#quick-capture")).to_be_hidden()
        page.goto(f"https://127.0.0.1:{port}/ui/#quick-capture")
        expect(page.get_by_text("Quick Capture is off.", exact=False)).to_be_visible()
        expect(page.locator("#quick-capture")).to_be_hidden()
        page.get_by_role("link", name="Integrations").click()
        expect(page.locator("#clip-state")).to_contain_text("Quick Capture is off")
        expect(page.locator("#open-capture")).to_be_hidden()
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        page.get_by_role("link", name="Settings").click()
        expect(page.locator("#preview")).to_be_visible()

        calls = len(backend.calls)
        requests = []
        page.on("request", lambda r: requests.append(r.url.split("/")[-1]))
        with page.expect_response("**/health") as health, page.expect_response("**/api/index") as index:
            page.locator("#advanced summary").first.click()
        healthy = health.value.json()
        assert healthy["semantic_search_available"] is True
        assert index.value.json()["spaces"] == [
            dict(space_id="default", index_state="unavailable", search_available=False, refresh_required=True)
        ]
        expect(page.get_by_text("Semantic index · ready", exact=True)).to_be_visible()
        expect(page.get_by_text("Search available", exact=True)).to_be_visible()
        expect(page.locator("main")).to_contain_text("ready · 3 indexed notes · 3 chunks")
        assert sorted(requests) == ["health", "index"]

        refresh = page.get_by_role("button", name="Refresh status")
        # Even a ready lifecycle and nonzero counts cannot establish availability by themselves.
        incomplete = healthy.copy()
        del incomplete["semantic_search_available"]
        page.route("**/health", lambda route: route.fulfill(json=incomplete), times=1)
        refresh.click()
        expect(page.get_by_text("Search availability unknown")).to_be_visible()
        expect(page.locator("main")).not_to_contain_text("Refresh required")

        page.route(
            "**/api/index", lambda route: route.fulfill(status=403, json={"detail": "scope_not_allowed"}), times=1
        )
        refresh.click()
        expect(page.get_by_text("Access denied for this workspace.")).to_be_visible()
        expect(refresh).to_be_enabled()
        expect(page.get_by_text("Search available", exact=True)).to_have_count(0)

        # A failed refresh must not reuse a prior success, even with a healthy-looking body.
        page.route("**/health", lambda route: route.fulfill(status=503, json=healthy), times=1)
        refresh.click()
        expect(page.get_by_text("Health unavailable.")).to_be_visible()
        expect(page.get_by_text("Search availability unknown")).to_be_visible()
        expect(page.locator("main")).not_to_contain_text("Refresh required")

        # A previous index can remain searchable while recovery is required.
        debt = dict(healthy, semantic_index_ready=False, semantic_index_state="error", full_sync_required=True)
        page.route("**/health", lambda route: route.fulfill(json=debt), times=1)
        refresh.click()
        expect(page.get_by_text("Semantic index · error")).to_be_visible()
        expect(page.get_by_text("Search available · Refresh required")).to_be_visible()

        # Stale embedding evidence makes search genuinely unavailable on the same WAL database.
        app.state.space_runtime.resource.invalidate_embedding_compatibility_cache()
        with page.expect_response("**/health") as health:
            refresh.click()
        assert health.value.json()["semantic_search_available"] is False
        expect(page.get_by_text("Search unavailable · Refresh required")).to_be_visible()
        assert len(backend.calls) == calls


def test_explicit_destinations(new_context, tmp_path, backend):  # noqa: F811
    settings = policy(named_settings.__wrapped__(tmp_path), write="deny")
    settings = policy(settings, "default", indexing="enabled")
    for folder in ("state", "guard"):
        (tmp_path / folder).mkdir()
    cert, key = certificate(tmp_path)

    def app_for_port(port):
        configured = settings.model_copy(update={
            "app_state_path": tmp_path / "state", "app_state_guard_path": tmp_path / "guard",
            "account_https_origin": f"https://127.0.0.1:{port}", "dashboard_quick_capture_enabled": True,
        })
        store = AccountStore(configured)
        claim(store, store.issue_proof("upgrade"))
        return create_app(settings=configured)

    with serve(None, cert, key, app_for_port=app_for_port) as port, ExitStack() as cleanup:
        url = f"https://127.0.0.1:{port}/ui/"
        context = new_context(ignore_https_errors=True)
        cleanup.callback(context.close)
        page = context.new_page()
        page.goto(url + "#quick-capture")
        page.locator("#login [name=username]").fill(USER)
        page.locator("#login [name=password]").fill(PASSWORD)
        page.get_by_role("button", name="Sign in", exact=True).click()
        dialog = page.locator("#quick-capture")
        destination = dialog.get_by_label("Destination workspace")
        expect(destination).to_have_value("")
        research = destination.locator('option[value="research"]')
        expect(research).to_have_js_property("disabled", True)
        # The server still enforces the write denial if the browser enables the option.
        research.evaluate("option => option.disabled = false")
        destination.select_option("research")
        dialog.get_by_label("Title").fill("Read-only")
        dialog.get_by_label("Source URL", exact=False).fill("https://example.org/")
        dialog.get_by_text("Save to Inbox").click()
        expect(dialog.get_by_role("status")).to_contain_text("authorized writable space")
        assert not (tmp_path / "research/Inbox").exists()
        page.keyboard.press("Escape")
        # Readability and the global toggle alone do not establish capture access.
        page.route("**/api/spaces", lambda route: route.fulfill(json={
            "capture": True, "spaces": [{"space_id": "default"}],
        }), times=1)
        page.reload()
        expect(page.get_by_text("Quick Capture needs a confirmed writable workspace.")).to_be_visible()
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        expect(dialog).to_be_hidden()
        page.reload()
        expect(page.locator("#scope")).to_have_value("")
        page.locator("#scope").select_option("research")
        expect(page.locator("aside [data-action=capture]")).to_be_hidden()
        expect(page.get_by_text("This workspace is read-only.", exact=False)).to_be_visible()
        page.locator("#scope").select_option("default")
        expect(page.locator("aside [data-action=capture]")).to_be_visible()
        # Named default also uses WAL. Service liveness alone says nothing about search.
        page.get_by_role("link", name="Settings").click()
        with page.expect_response("**/health") as health:
            page.locator("#advanced summary").first.click()
        assert health.value.json() == {"ok": True}
        expect(page.get_by_text("Search availability unknown")).to_be_visible()
        expect(page.locator("main")).not_to_contain_text("Refresh required")
        with page.expect_request("**/api/index") as index:
            page.locator("#scope").select_option("research")
        assert index.value.post_data_json == {"spaces": ["research"]}
        expect(page.get_by_text("Semantic index · disabled")).to_be_visible()
        expect(page.get_by_text("Search unavailable", exact=True)).to_be_visible()
        # A stale row for a different selection must never replace this workspace's status.
        foreign = dict(space_id="default", index_state="ready", search_available=True, refresh_required=False)
        page.route("**/api/index", lambda route: route.fulfill(json={"spaces": [foreign]}), times=1)
        page.get_by_role("button", name="Refresh status").click()
        expect(page.get_by_text("Search availability unknown")).to_be_visible()
        page.get_by_role("link", name="Home").click()
        page.locator("#scope").select_option("default")
        page.locator("nav").get_by_role("button", name="Search").click()
        page.get_by_role("checkbox", name="default").uncheck()
        page.get_by_role("checkbox", name="research").check()
        field = page.get_by_role("searchbox")
        field.fill("Independent")
        with page.expect_request("**/api/literal") as literal:
            field.press("Enter")
        assert literal.value.post_data_json["spaces"] == ["research"]
        page.locator(".tabs").get_by_text("Semantic").click()
        with page.expect_request("**/api/related") as semantic:
            field.press("Enter")
        assert semantic.value.post_data_json["spaces"] == ["research"]
        with page.expect_request("**/api/literal") as automatic:
            page.locator(".tabs").get_by_text("Literal").click()
        assert automatic.value.post_data_json["spaces"] == ["research"]
        expect(page.locator("#scope")).to_have_value("default")
        page.locator("nav").get_by_role("button", name="Home").click()
        page.locator("#scope").select_option("research")
        page.locator(".doc").filter(has_text="same").click()
        expect(page.locator("article h1")).to_have_text("research")
        expect(page.locator("article .meta")).to_contain_text("research /")
        second = context.new_page()
        second.goto(url + "account/")
        second.get_by_role("button", name="Sign out", exact=True).click()
        expect(second.locator("#login")).to_be_visible()
        page.bring_to_front()
        expect(page.locator("article")).to_have_count(0)
        expect(page.locator("#login")).to_be_visible()
