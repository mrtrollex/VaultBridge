# VB-158 browser qualification

## Historical Chrome and Edge qualification from 2026-12-07

The original Windows implementation session recorded these results for Chrome 158.0.8127.89 and
Edge 158.0.4370.61 using Playwright 1.63.0 and disposable browser profiles.

| Check | Chrome | Edge |
| --- | --- | --- |
| Unpacked MV3 browser suite | 3 passed in 5.62 s | 3 passed in 6.69 s |
| Native context-menu selection | Preview preserved the source URL and selected words. The browser returned line breaks as spaces. | Same behavior observed. |
| Keyboard copy with Clipboard API rejection injected | Copied and pasted the exact fallback clip. | Copied and pasted the exact fallback clip. |
| Public YouTube watch page | Preview included the channel and a playback timestamp after the watch metadata was ready. | Same behavior observed. |

The three automated cases exercised HTTPS at the root and a proxy prefix, explicit space and Save,
and YouTube metadata and fallback fixtures. The command was
`python -m pytest -q -o addopts= tests/e2e/test_web_clipper.py --browser chromium --browser-channel <channel> --tb=short`,
with `chrome` and `msedge`. Unpacked installation used DevTools. The developer-mode folder picker
was not exercised.

The implementation transcript places these runs in the pre-repair working tree on
`feat/vaultbridge-web-clipper`, with starting HEAD `28120ec` and uncommitted changes. The branded
automated results preceded the preview stylesheet adjustment. The retained native menu, public
YouTube and keyboard copy observations were recorded in later probes. The retained browser logs
contain outcomes and chronology, but no per-run fingerprint or immutable source snapshot.
The exact historical source identity of the branded qualification cannot be established.

## Source-matched managed validation from 2026-12-07

The retained managed report for run `f4e0fd92-6ef1-4167-8a5d-83db37ea7928` records lint,
full Python, compilation and bundled Chromium results for the isolated pre-repair review
checkout. The following identities match its source-before and source-after records and the
original review packet. They apply to that managed run.

- HEAD `28120ec06f2cdbc9e0cd7871f7755c8b9b01cb49`
- Git-visible delta SHA-256 `f0f86a6a5859b4bcd79106edc218446c5c8be8e6c0f9b49ac94396321bbfb603`
- Raw tracked inputs SHA-256 `1c30730b1173ceb7910d258c510dfa718a320f92093f83eafcb2cb336b6ee680`

## Focused repair evidence from 2026-12-08

On Windows build 26300 with Playwright 1.63.0, the new boundary regression reproduced an oversized
clip accepted by the extension before the repair. On the repaired source it verified extension and
Dashboard agreement at 65,536 imported UTF-8 bytes and one byte over for ASCII, multibyte text,
longer Markdown fences, and channel attribution included in the body.

- Chrome 158.0.8127.89 and Edge 158.0.4370.61 each passed
  `tests/e2e/test_web_clipper.py::test_clip_size_matches_dashboard_import` using their respective
  `--browser-channel` values. Only the size-boundary case was rerun on the branded browsers.
- Bundled Chromium passed all 22 cases in `tests/e2e/test_web_clipper.py` and
  `tests/e2e/test_named_quick_capture.py`. Scoped Ruff and the extension JavaScript syntax check passed.

Source identities before and after the focused checks, prior to adding this evidence document and its
manifest, matched on HEAD `28120ec06f2cdbc9e0cd7871f7755c8b9b01cb49`.

- Git-visible delta SHA-256 `01eb2456aaedfc0f7cec9ea2f496b929ac6a807e670e1faf00b62204ed69d8af`
- Raw tracked inputs SHA-256 `64bd2712c6c395800e651f21913d1eedf4c5306562113dee2afb108395208f86`
