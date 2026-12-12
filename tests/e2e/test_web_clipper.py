"""Unpacked MV3 qualification against disposable pages and a administrator application."""

import base64
import io
import json
import wave
from contextlib import contextmanager
from pathlib import Path

import pytest
from playwright.sync_api import expect

from app.core.config import Settings
from app.main import create_app
from app.services.account_state import AccountStore
from tests.e2e.named_server import certificate, serve
from tests.storage_confirmation import confirmed_settings
from tests.test_local_account import PASSWORD, USER, claim


@contextmanager
def clip_server(root, prefix):
    for name in ("research", "state", "guard"):
        (root / name).mkdir()
    requests = []

    def for_port(port):
        settings = confirmed_settings(Settings(
            vault_path=root / "research", semantic_data_path=root / "data",
            app_state_path=root / "state", app_state_guard_path=root / "guard",
            dashboard_quick_capture_enabled=True, account_https_origin=f"https://127.0.0.1:{port}",
        ), root / "storage.json")
        settings._automatic_indexing = False
        store = AccountStore(settings)
        claim(store, store.issue_proof("fresh"))
        app = create_app(settings=settings)

        async def route(scope, receive, send):
            if scope["type"] == "http":
                if scope["path"].endswith("/ui/account/api/capture") and scope["method"] == "POST":
                    requests.append(scope["path"])
                scope = {**scope, "root_path": prefix}
            await app(scope, receive, send)
        return route

    with serve(None, *certificate(root), app_for_port=for_port) as port:
        yield {"url": f"https://127.0.0.1:{port}{prefix}", "writes": requests}


def paste_clip(panel, text):
    panel.locator("#capture-clip").evaluate("""(target, text) => {
      const data = new DataTransfer();
      data.setData("text/plain", text);
      data.setData("text/html", '<img src="https://invalid.test/image">');
      target.dispatchEvent(new ClipboardEvent("paste", {clipboardData: data, bubbles: true, cancelable: true}));
    }""", text)




EXTENSION = Path(__file__).resolve().parents[2] / "extensions" / "web-clipper"


@pytest.fixture
def extension_browser(playwright, browser_name, browser_type_launch_args, tmp_path):
    if browser_name != "chromium":
        pytest.skip("The unpacked MV3 clipper targets Chrome and Edge")
    manifest = json.loads((EXTENSION / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3
    assert set(manifest["permissions"]) == {"activeTab", "contextMenus", "scripting", "storage"}
    assert not ({"host_permissions", "optional_host_permissions", "content_scripts", "externally_connectable"}
                & manifest.keys())

    def open_browser(**options):
        context = playwright.chromium.launch_persistent_context(
            tmp_path / "extension-profile",
            **{"channel": "chromium", **browser_type_launch_args, **options,
               "args": ["--enable-unsafe-extension-debugging"],
               "ignore_default_args": ["--disable-extensions"]},
        )
        return context

    return open_browser


def load_extension(context):
    cdp = context.browser.new_browser_cdp_session()
    with context.expect_event(
        "serviceworker", predicate=lambda worker: worker.url.startswith("chrome-extension://")
    ) as ready:
        extension = cdp.send("Extensions.loadUnpacked", {"path": str(EXTENSION)})["id"]
    worker = ready.value
    assert worker.url == f"chrome-extension://{extension}/worker.js"
    assert worker.evaluate("chrome.action.onClicked.hasListeners()")
    return cdp, extension, worker


def clip_tab(context, page, cdp, extension):
    page.bring_to_front()
    targets = cdp.send("Target.getTargets", {"filter": [{"type": "tab"}, {"exclude": True}]})["targetInfos"]
    target, = [tab for tab in targets if tab["url"] == page.url and tab["embedderData"]["tabActive"]]
    with context.expect_page() as opened:
        cdp.send("Extensions.triggerAction", {"id": extension, "targetId": target["targetId"]})
    preview = opened.value
    expect(preview.locator("#status")).not_to_have_text("Preparing clip…")
    return preview


@pytest.mark.parametrize("prefix", ["", "/proxy"], ids=["root-https", "prefix-https"])
def test_unpacked_clipper_copies_and_saves_in_the_only_space(extension_browser, tmp_path, prefix):
    with (
        clip_server(tmp_path, prefix) as server,
        extension_browser(ignore_https_errors=True) as context,
    ):
        cdp, extension, worker = load_extension(context)
        requests = []
        context.on("request", lambda request: requests.append(request.url))
        page = context.pages[0]
        source = "https://source.example.test/article"
        page.route(source, lambda route: route.fulfill(
            content_type="text/html; charset=utf-8", body="<title>Žltý článok</title>"
        ))
        page.goto(source)
        preview = clip_tab(context, page, cdp, extension)
        expect(preview.locator("#title")).to_have_text("Žltý článok")
        expect(preview.locator("#source")).to_have_text(source)
        assert worker.evaluate("chrome.storage.session.get()") == {}
        assert [url for url in requests if url.startswith(("http://", "https://"))] == [source]

        # Fail the browser API once and use the selectable plain-text fallback.
        preview.evaluate("""() => { navigator.clipboard.writeText = () => Promise.reject(new Error("denied")); }""")
        preview.get_by_role("button", name="Copy clip").click()
        fallback = preview.get_by_label("Clip text for manual copy")
        assert json.loads(fallback.input_value()) == {
            "version": "vaultbridge-clip/1", "title": "Žltý článok", "source": source,
        }
        assert fallback.evaluate("node => node.selectionEnd - node.selectionStart") == len(fallback.input_value())
        preview.evaluate("delete navigator.clipboard.writeText")
        preview.get_by_role("button", name="Copy clip").click()
        expect(preview.locator("#status")).to_contain_text("Clip copied")

        dashboard_url = server["url"] + "/ui/"
        preview.get_by_label("VaultBridge Dashboard URL").fill(dashboard_url)
        preview.get_by_role("button", name="Save shortcut").click()
        assert worker.evaluate("chrome.storage.local.get()") == {"dashboardUrl": dashboard_url}
        with context.expect_page() as opened:
            preview.get_by_role("link", name="Open Quick Capture").click()
        dashboard = opened.value
        expect(dashboard).to_have_url(dashboard_url + "#quick-capture")
        dashboard.locator("#login [name=username]").fill(USER)
        dashboard.locator("#login [name=password]").fill(PASSWORD)
        dashboard.get_by_role("button", name="Sign in", exact=True).click()
        panel = dashboard.locator("#quick-capture")
        panel.locator("summary").click()
        paste = panel.locator("#capture-clip")
        expect(paste).to_be_enabled()
        paste.press("ControlOrMeta+V")
        expect(panel.get_by_label("Source URL")).to_have_value(source)
        choice = panel.get_by_label("Destination workspace")
        expect(choice.locator("option")).to_have_text(["Choose a space", "default"])
        expect(choice).to_have_value("default")
        assert not server["writes"]
        panel.get_by_label("Content", exact=True).fill("Manual transcript\nSecond line")
        panel.locator("summary").click()
        panel.get_by_role("button", name="Save to Inbox").click()
        expect(panel.get_by_role("status")).to_contain_text("Saved to default")
        note, = (tmp_path / "research" / "Inbox" / "Captures").glob("*.md")
        assert note.read_text(encoding="utf-8").endswith("Manual transcript\nSecond line")
        assert len(server["writes"]) == 1

        preview.reload()
        expect(preview.locator("#status")).to_contain_text("No clip available")
        expect(preview.get_by_role("link", name="Open Quick Capture")).to_have_attribute(
            "href", dashboard_url + "#quick-capture"
        )


def test_clip_size_matches_dashboard_import(extension_browser, tmp_path):
    with (
        clip_server(tmp_path, "") as server,
        extension_browser(ignore_https_errors=True) as context,
    ):
        _, extension, _ = load_extension(context)
        dashboard = context.pages[0]
        dashboard.goto(server["url"] + "/ui/#quick-capture")
        dashboard.locator("#login [name=username]").fill(USER)
        dashboard.locator("#login [name=password]").fill(PASSWORD)
        dashboard.get_by_role("button", name="Sign in", exact=True).click()
        panel = dashboard.locator("#quick-capture")
        panel.locator("summary").click()
        expect(panel.locator("#capture-clip")).to_be_enabled()
        dashboard.on("dialog", lambda dialog: dialog.accept())
        body = panel.get_by_label("Content", exact=True)
        preview = context.new_page()
        preview.goto(f"chrome-extension://{extension}/preview.html")
        preview.evaluate("""() => {
          chrome.scripting.executeScript = async () => [{result: {channel: "Demo Channel", time: null}}];
          chrome.tabs.get = async () => ({url: "https://www.youtube.com/watch?v=abcdefghijk"});
        }""")

        channel = "YouTube channel: Demo Channel\n\n"
        cases = [
            ("a" * 65_527, ""),
            ("é" * 32_763 + "a", ""),
            ("~" * 10 + "a" * 65_501, ""),
            ("a" * (65_527 - len(channel)), channel),
        ]
        for selection, prefix in cases:
            source = "https://www.youtube.com/watch?v=abcdefghijk" if prefix else "https://source.example.test/"
            for suffix in ("", "b"):
                selected = selection + suffix
                result = preview.evaluate("""async ({source, selected}) => {
                  const {captureTab} = await import("./capture.js");
                  return captureTab({id: 1, title: "Clip limit", url: source}, selected);
                }""", {"source": source, "selected": selected})
                dashboard.bring_to_front()
                expect(panel.locator("#capture-clip")).to_be_enabled()
                if suffix:
                    assert "text" not in result, "The extension staged a clip the Dashboard rejects"
                    assert "exceeds the capture size limits" in result["error"]
                    previous_body = body.input_value()
                    paste_clip(panel, json.dumps({
                        "version": "vaultbridge-clip/1", "title": "Too large",
                        "source": source, "content": prefix + selected,
                    }))
                    expect(panel.get_by_role("status")).to_contain_text("within the capture size limits")
                    assert body.input_value() == previous_body
                else:
                    assert json.loads(result["text"])["content"] == prefix + selected
                    paste_clip(panel, result["text"])
                    expect(panel.get_by_role("status")).to_contain_text("Clip imported")
                    assert len(body.input_value().encode("utf-8")) == 65_536
        assert not server["writes"]


def test_unpacked_youtube_metadata_and_conservative_fallbacks(extension_browser):
    audio = io.BytesIO()
    with wave.open(audio, "wb") as file:
        file.setparams((1, 1, 8000, 0, "NONE", "not compressed"))
        file.writeframes(b"\x80" * 24_000)
    sample = base64.b64encode(audio.getvalue()).decode("ascii")
    watch = "https://www.youtube.com/watch?v=abcdefghijk"
    html = f"""<title>Film</title><link rel="canonical" href="{watch}">
      <ytd-watch-flexy video-id="abcdefghijk"><ytd-watch-metadata>
        <div id="owner"><div id="channel-name"><a href="/@demo">Demo Channel</a></div></div>
      </ytd-watch-metadata><ytd-player><div id="movie_player">
        <div class="html5-video-container"><video class="html5-main-video"
          src="data:audio/wav;base64,{sample}" preload="auto"></video></div>
      </div></ytd-player></ytd-watch-flexy>"""

    with extension_browser() as context:
        cdp, extension, _ = load_extension(context)
        page = context.pages[0]
        page.route("https://www.youtube.com/**", lambda route: route.fulfill(body=html))
        page.route("https://youtu.be/**", lambda route: route.fulfill(body="<title>Short link</title>"))
        page.goto(watch)
        page.wait_for_function("document.querySelector('video').readyState >= 2")
        page.locator("video").evaluate("video => { video.currentTime = 1.5; }")
        page.wait_for_function(
            """() => {
              const video = document.querySelector("video");
              return video.currentTime === 1.5 && !video.seeking;
            }"""
        )
        preview = clip_tab(context, page, cdp, extension)
        expect(preview.locator("#source")).to_have_text(watch + "&t=1")
        expect(preview.locator("#content")).to_have_text("YouTube channel: Demo Channel")
        preview.close()

        page.locator("#movie_player").evaluate("player => player.classList.add('ad-showing')")
        preview = clip_tab(context, page, cdp, extension)
        expect(preview.locator("#source")).to_have_text(watch)
        preview.close()

        page.goto(watch + "&t=invalid")
        page.locator("ytd-watch-flexy").evaluate("watch => watch.setAttribute('video-id', 'zbcdefghijk')")
        preview = clip_tab(context, page, cdp, extension)
        expect(preview.locator("#source")).to_have_text(watch)
        expect(preview.locator("#content")).to_be_hidden()
        preview.close()

        page.goto("https://youtu.be/abcdefghijk?t=1m5s")
        preview = clip_tab(context, page, cdp, extension)
        expect(preview.locator("#source")).to_have_text(watch + "&t=65")
        expect(preview.locator("#content")).to_be_hidden()
        preview.close()

        page.goto("https://www.youtube.com/shorts/abcdefghijk")
        preview = clip_tab(context, page, cdp, extension)
        expect(preview.locator("#source")).to_have_text(page.url)
        expect(preview.locator("#content")).to_be_hidden()
        preview.close()

        page.goto("data:text/html,Restricted")
        preview = clip_tab(context, page, cdp, extension)
        expect(preview.locator("#status")).to_have_text("Open an HTTP or HTTPS page to capture it.")
        expect(preview.get_by_role("button", name="Copy clip")).to_be_hidden()
