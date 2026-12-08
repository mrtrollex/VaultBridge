"""Quick Capture browser flows over the production named Dashboard HTTPS boundary."""

import json

import pytest
from playwright.sync_api import expect

from tests.e2e import test_named_dashboard as dashboard
from tests.e2e.named_server import KEY, named_server
from tests.e2e.test_named_dashboard import LOCK, open_page

named_context = dashboard.named_context


@pytest.fixture(params=["", "/proxy"], ids=["root-https", "prefix-https"])
def named(tmp_path, request):
    def prepare(rows):
        rows[1]["write"] = "allow"

    with named_server(tmp_path, request.param, prepare=prepare, quick_capture=True) as server:
        yield server


def open_capture(context, named, *, grant=True):
    page = open_page(context, named)
    page.get_by_label("Existing API key").fill(KEY)
    if grant:
        page.get_by_label("Enable Quick Capture for 24 hours").check()
    page.get_by_role("button", name="Unlock", exact=True).click()
    page.get_by_role("button", name="Quick Capture", exact=True).click()
    panel = page.locator("#quick-capture")
    expect(panel.get_by_label("Knowledge Space").locator("option")).to_have_count(3)
    return page, panel


def draft(panel, space="research"):
    panel.get_by_label("Knowledge Space").select_option(space)
    panel.get_by_label("Title", exact=True).fill("A source worth keeping")
    panel.get_by_label("Source URL").fill("https://example.test/article")
    panel.get_by_label("Tags", exact=False).fill("browser, reading")


def writes(server):
    return [row for row in server["observations"] if row["method"] == "POST" and row["path"].endswith("/ui/capture")]


CLIP = {"version": "vaultbridge-clip/1", "title": "Čítanie", "source": "https://example.test/clip"}


def paste_clip(panel, text):
    panel.get_by_label("Paste a Web Clipper clip").evaluate("""(target, text) => {
      const data = new DataTransfer();
      data.setData("text/plain", text);
      data.setData("text/html", '<img src="https://invalid.test/image">');
      target.dispatchEvent(new ClipboardEvent("paste", {clipboardData: data, bubbles: true, cancelable: true}));
    }""", text)


def test_clip_import_validates_before_replacing_and_saves_literal_text(named_context, named, tmp_path):
    page, panel = open_capture(named_context, named)
    title = panel.get_by_label("Title", exact=True)
    source = panel.get_by_label("Source URL")
    tags = panel.get_by_label("Tags", exact=False)
    choice = panel.get_by_label("Knowledge Space")
    content = panel.get_by_label("Content", exact=True)
    draft(panel)
    invalid = [
        "{", {**CLIP, "version": "vaultbridge-clip/2"}, {**CLIP, "space_id": "research"},
        {**CLIP, "source": "javascript:alert(1)"}, {**CLIP, "source": "https://user:pass@example.test"},
        {**CLIP, "content": "é" * 32769}, {**CLIP, "content": None},
    ]
    for data in invalid:
        paste_clip(panel, data if isinstance(data, str) else json.dumps(data))
        expect(panel.get_by_role("status")).to_contain_text("Paste a valid Web Clipper clip")
        expect(title).to_have_value("A source worth keeping")
        expect(choice).to_have_value("research")

    text = "Žltý výber\n~~~\n![[private.png]]\n<img src=https://invalid.test/image>"
    payload = json.dumps({**CLIP, "content": text})
    page.once("dialog", lambda dialog: dialog.dismiss())
    paste_clip(panel, payload)
    expect(title).to_have_value("A source worth keeping")
    page.once("dialog", lambda dialog: dialog.accept())
    paste_clip(panel, payload)
    expect(title).to_have_value(CLIP["title"])
    expect(source).to_have_value(CLIP["source"])
    expect(tags).to_have_value("")
    expect(choice).to_have_value("")
    literal = f"~~~~\n{text}\n~~~~\n"
    expect(content).to_have_value(literal)
    assert not panel.locator("img").count()
    assert not writes(named)
    assert CLIP["source"] not in page.url
    assert not page.evaluate("(source) => JSON.stringify(localStorage).includes(source)", CLIP["source"])
    assert not page.evaluate("sessionStorage.length")

    content.fill(literal + "\nManual transcript line")
    tags.fill("video, reading")
    panel.get_by_role("button", name="Save capture").click()
    assert not writes(named)
    choice.select_option("research")
    panel.get_by_role("button", name="Save capture").click()
    expect(panel.get_by_role("status")).to_contain_text("Saved to research")
    note, = (tmp_path / "research" / "Inbox" / "Captures").glob("*.md")
    markdown = note.read_text(encoding="utf-8")
    assert CLIP["source"] in markdown
    assert markdown.endswith(literal + "\nManual transcript line")
    assert len(writes(named)) == 1


def test_clip_shortcut_opens_after_unlock_and_never_adopts_dashboard_scope(named_context, named):
    page = named_context.new_page()
    page.goto(named["url"] + "/ui/#quick-capture")
    panel = page.locator("#quick-capture")
    expect(panel).to_be_hidden()
    page.get_by_label("Existing API key").fill(KEY)
    page.get_by_label("Enable Quick Capture for 24 hours").check()
    page.get_by_role("button", name="Unlock", exact=True).click()
    expect(panel).to_be_visible()
    expect(page.locator("#spaces")).to_be_hidden()
    expect(panel.get_by_label("Paste a Web Clipper clip")).to_be_enabled()
    paste_clip(panel, json.dumps(CLIP))
    expect(panel.get_by_label("Knowledge Space")).to_have_value("")
    page.get_by_role("button", name="Log out", exact=True).click()
    expect(panel).to_be_hidden()
    expect(panel.get_by_label("Source URL")).to_have_value("")
    assert not writes(named)


@pytest.mark.parametrize("logout", [False, True], ids=["discovery-completes", "logout-cancels"])
def test_early_capture_navigation_during_space_discovery(named_context, named, logout):
    page = open_page(named_context, named)
    barrier = named["barrier"]
    barrier.arm("GET", path="/api/v1/knowledge/spaces")
    page.get_by_label("Existing API key").fill(KEY)
    page.get_by_label("Enable Quick Capture for 24 hours").check()
    page.get_by_role("button", name="Unlock", exact=True).click()
    assert barrier.entered.wait(10)
    page.get_by_role("button", name="Quick Capture", exact=True).click()
    choice = page.locator("#quick-capture").get_by_label("Knowledge Space")
    expect(choice).to_be_disabled()
    expect(choice.locator("option")).to_have_count(1)

    if logout:
        with page.expect_event("requestfailed", predicate=lambda req: req.url.endswith("/api/v1/knowledge/spaces")):
            page.get_by_role("button", name="Log out", exact=True).click()
        expect(page.locator("#session-message")).to_contain_text("removal confirmed")
        barrier.release.set()
        assert barrier.finished.wait(10)
        expect(page.locator("#quick-capture")).to_be_hidden()
        expect(choice.locator("option")).to_have_count(1)
    else:
        barrier.release.set()
        expect(choice.locator("option")).to_have_text(["Choose a space", "default", "research"])
        expect(choice).to_be_enabled()
        expect(choice).to_have_value("")
        page.get_by_role("button", name="Spaces", exact=True).click()
        expect(page.locator("#spaces")).to_be_visible()
        expect(page.locator("#spaces")).to_have_attribute("aria-busy", "false")
        assert not any(path.endswith("/api/v1/knowledge/spaces/status") for _, path in named["inventory"])
    requests = [path for method, path in named["inventory"]
                if method == "GET" and path.endswith("/api/v1/knowledge/spaces")]
    assert len(requests) == 1


def test_url_only_save_retains_explicit_space_after_denial(named_context, named, tmp_path):
    page, panel = open_capture(named_context, named)
    page.set_viewport_size({"width": 320, "height": 700})
    expect(panel.get_by_label("Knowledge Space")).to_have_value("")
    draft(panel, "default")
    panel.get_by_role("button", name="Save capture").press("Enter")
    expect(panel.get_by_role("status")).to_contain_text("unavailable for capture")
    expect(panel.get_by_label("Title", exact=True)).to_have_value("A source worth keeping")
    panel.get_by_label("Knowledge Space").select_option("research")
    panel.get_by_role("button", name="Save capture").press("Enter")
    expect(panel.get_by_role("status")).to_contain_text("Saved to research")
    expect(panel.get_by_label("Knowledge Space")).to_have_value("research")
    for label in ("Title", "Content", "Source URL"):
        expect(panel.get_by_label(label, exact=True)).to_have_value("")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    notes = list((tmp_path / "research" / "Inbox" / "Captures").glob("*.md"))
    assert len(notes) == 1 and notes[0].read_text(encoding="utf-8").endswith("\nhttps://example.test/article")
    assert not (tmp_path / "default" / "Inbox").exists()
    assert len(writes(named)) == 2
    assert all(not row["query"] and b"authorization" not in row["headers"] for row in writes(named))


def test_normal_unlock_stays_read_only(named_context, named, tmp_path):
    page, panel = open_capture(named_context, named, grant=False)
    paste_clip(panel, json.dumps({**CLIP, "source": "https://example.test/article"}))
    panel.get_by_label("Knowledge Space").select_option("research")
    panel.get_by_role("button", name="Save capture").click()
    expect(panel.get_by_role("status")).to_contain_text("Quick Capture is locked")
    expect(panel.get_by_label("Source URL")).to_have_value("https://example.test/article")
    page.get_by_role("button", name="Spaces", exact=True).click()
    expect(page.locator("#spaces")).to_be_visible()
    assert not (tmp_path / "research" / "Inbox").exists()


def test_committed_response_lost_blocks_resubmit(named_context, named, tmp_path):
    page, panel = open_capture(named_context, named)
    draft(panel)

    def lose_response(route):
        response = route.fetch(max_redirects=0)
        assert response.ok
        route.fulfill(status=200, content_type="application/json", body="{")

    page.route("**/ui/capture", lose_response)
    panel.get_by_role("button", name="Save capture").click()
    expect(panel.get_by_role("status")).to_contain_text("Save outcome unknown")
    expect(panel.get_by_role("button", name="Save capture")).to_be_disabled()
    expect(panel.get_by_label("Paste a Web Clipper clip")).to_be_disabled()
    paste_clip(panel, json.dumps(CLIP))
    expect(panel.get_by_role("status")).to_contain_text("Save outcome unknown")
    note, = (tmp_path / "research" / "Inbox" / "Captures").glob("*.md")
    expect(panel.get_by_role("status")).to_contain_text(note.stem)
    page.get_by_role("button", name="Spaces", exact=True).click()
    page.get_by_role("button", name="Quick Capture", exact=True).click()
    expect(panel.get_by_role("button", name="Save capture")).to_be_disabled()
    assert len(writes(named)) == 1


def test_logout_blanks_in_flight_capture_and_suppresses_late_response(named_context, named, tmp_path):
    page, panel = open_capture(named_context, named)
    draft(panel)
    barrier = named["barrier"]
    barrier.arm("POST", path="/ui/capture")
    panel.get_by_role("button", name="Save capture").click()
    assert barrier.entered.wait(10)
    expect(panel.get_by_role("button", name="Save capture")).to_be_disabled()
    expect(panel.get_by_label("Paste a Web Clipper clip")).to_be_disabled()
    page.get_by_role("button", name="Log out", exact=True).click()
    expect(page.locator("#session-message")).to_contain_text("removal confirmed")
    expect(panel).to_be_hidden()
    expect(panel.get_by_label("Title", exact=True)).to_have_value("")
    expect(panel.get_by_role("status", include_hidden=True)).to_have_text("")
    barrier.release.set()
    assert barrier.finished.wait(10)
    expect(panel.get_by_role("status", include_hidden=True)).to_have_text("")
    assert len(writes(named)) == 1
    assert len(list((tmp_path / "research" / "Inbox" / "Captures").glob("*.md"))) == 1


def test_leaving_view_cancels_queued_capture_before_dispatch(named_context, named):
    page, panel = open_capture(named_context, named)
    draft(panel)
    page.evaluate("""lock => new Promise(ready => {
      void navigator.locks.request(lock, () => new Promise(release => {
        window.releaseTestLock = release;
        ready();
      }));
    })""", LOCK)
    panel.get_by_role("button", name="Save capture").click()
    expect(panel.get_by_role("button", name="Save capture")).to_be_disabled()
    page.get_by_role("button", name="Spaces", exact=True).click()
    page.evaluate("""async lock => {
      window.releaseTestLock();
      await navigator.locks.request(lock, () => {});
    }""", LOCK)
    page.get_by_role("button", name="Quick Capture", exact=True).click()
    expect(panel.get_by_role("button", name="Save capture")).to_be_enabled()
    expect(panel.get_by_label("Title", exact=True)).to_have_value("A source worth keeping")
    assert not writes(named)
