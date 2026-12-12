# VB-161E administrator application qualification

The approved Deep Ocean reference is a disposable local artifact. The PNG files here are Chromium
renders of the production application served over local TLS with a disposable test vault. Each platform
has Home, reader, Search, Settings, Integrations and capture at 1360 × 900, plus navigation, reader
and capture at 320 × 740 CSS pixels. The loopback port belongs to the disposable test server.

The two ordered runs in [qualification.json](qualification.json) used the same application, tests,
scripts and dependency files. Windows ran from the checkout. WSL ran on a native Linux filesystem
after copying the exact inputs and comparing digests before and after the tests. The digest is SHA-256
of a UTF-8 compact, sorted-key JSON object mapping Git-visible tracked and non-ignored untracked paths
under app, tests, scripts, pyproject.toml, requirements.txt and requirements-dev.txt to their raw
SHA-256 values. The managed report separately identifies the entire checkout including this evidence.

The initial mixed runs on both platforms exposed a test-order conflict. The synchronous Playwright
session had already started its event loop when the MCP middleware test called asyncio.run().
The ordered runs put all unit checks before browser checks with unchanged tests, assertions and
source bytes. The managed workflow uses separate pytest processes for those suites.

To reproduce the browser renders, set VB161E_SCREENSHOTS to an empty output directory and run
`python -m pytest -o addopts= -q tests/e2e/test_admin_library.py --browser=chromium`.
The two browser cases cover root and proxy-prefix URLs, signed-in reads, link safety, filters,
coverage, account revocation, history, explicit destinations, denied capture, clip paste and an
actual atomic Inbox save. The partial coverage example modifies a real Query response in the test
browser. Semantic unavailability and an unconfirmed save use injected error responses. The semantic
score check observes the submitted threshold. These checks do not measure ranking quality, physical
mobile hardware or an external proxy installation. No machine credentials are included in the renders.

The local application retains the older dashboard path when administrator HTTPS is unconfigured.
Legacy removal and deployment consolidation belong to VB-161F.
