# VB-156E Dashboard qualification

The [final owner disposition](#final-owner-disposition-for-v160) records the accepted v1.6.0
qualification limits. The replacement managed result and its original source fingerprints are
retained with the review packet.

The candidate starts at PR #167 merge `927f2d6f3e5a01893dcb1d90c739ccf00ddaa97c`.
Qualification covers legacy Dashboard compatibility, named sessions, readable-space discovery,
selected status, Browse, raw Markdown Reader, federated Search and the opt-in Quick Capture route.
The [ADR 0011 release gate](adr/0011-named-knowledge-spaces-dashboard.md#vb-156e--integrated-browser-accessibility-and-release-hardening),
[ADR 0012](adr/0012-vb-156b-qualification-amendment.md) and
[VB-157 amendment](adr/0011-named-knowledge-spaces-dashboard.md#17-vb-157-quick-capture-amendment)
define the scope. VB-156D Query and Relationships UI are deferred.

## Evidence boundary

| Area | Evidence |
| --- | --- |
| Merged baseline | [Exact PR #167 merge CI](https://github.com/mrtrollex/VaultBridge/actions/runs/47637573080) passed Python, Chromium and Docker. It predates the candidate changes. |
| Retained session evidence | [VB-156B source-bound evidence](evidence/vb-156b-final/README.md) records the historical five-profile session, proxy, privacy, history and accessibility cases and their limits. Its source fingerprint applies to the recorded B inputs. |
| Retained content evidence | [VB-156C qualification](VB156C_QUALIFICATION.md) records the historical Browse, Reader and Search profile runs and the original Windows Firefox failure. |
| Candidate backend | The grant-expiry regression reached the owner before the fix and now returns 403 before dispatch while read access remains valid. Native Windows focused backend passed 93 cases. Native WSL focused backend passed 464 cases with one Windows-handle-only skip. |
| Candidate accessibility | The early-navigation test reproduced the stuck busy state at root and prefix HTTPS. Its assertion checks that discovery still populates capture destinations, Spaces returns idle and hidden status was skipped. Existing keyboard, narrow-reflow, contrast and reduced-motion checks remain part of the selected suites. |
| Candidate local image | The normal Dockerfile built `sha256:c35534fb9e27f9771c3ffa5a86663147296f08f0d4dccbb80464583dbcb54555` on WSL Linux/amd64. The legacy synthetic gate exercised Dashboard, authenticated reads, semantic readiness, CLI, restart and clean shutdown. The named synthetic gate served all 11 exact bundled assets, checked privacy and disabled-capture responses, and verified clean shutdown. Named semantic runtime and published digest checks are separate. |
| Candidate Windows browsers | Windows 11 build 26300, Playwright 1.63.0. Firefox 155.0 rev. 1543 passed 292 primary and 15 proxy and qualification cases. Chromium 153.0.8010.12 rev. 1243 passed the 26-case focused capture, selection, Browse, proxy and accessibility run. That run exercised Enter/Space activation, visible focus, 320/375/1280 px Spaces reflow and 320 px Capture reflow. Windows WebKit remains outside the eligible profile set. |
| Candidate WSL browsers | Playwright 1.64.1 on native WSL/Linux. Chromium 156.0.8078.4 rev. 1248 had 337 passes and one failure. Firefox 157.0 rev. 1555 and WebKit 27.2 rev. 2370 each passed 338 cases. Five engine-independent cases passed. This run covers the full E2E suite, including direct root and prefix HTTPS and trusted TLS termination. See `.agent/vb156e-wsl-browser.xml`. |
| Initial managed validation | The native WSL `agent_finish.py --parallel-pytest` run passed Ruff, compile, Chromium E2E, Compose, Docker build and MCP dependency/stdio/HTTP. Canonical pytest failed two assertions still pinned to v1.5.0. Both now expect v1.6.0. The subsequent focused release suite passed 123 cases with two skips each on Windows and WSL. The initial result remains a failure. |

Candidate browser and managed run records live under `.agent/` at the qualification checkout.
The [source evidence convention](CODEX_PLAYBOOK.md#declare-durable-qualification-evidence) applies
to release-candidate manifests. The local browser input digest list
`vb156e-browser-inputs.sha256` has SHA-256
`5d0508196464639129e45a39e28f12933e0e307dd3f3c9646586dc7f9f7c6e6d` and matches the current
113 application, E2E and dependency/config inputs in the WSL copy.

## Final owner disposition for v1.6.0

The owner recorded these decisions under
[ADR 0012](adr/0012-vb-156b-qualification-amendment.md#final-vb-156e-owner-disposition-for-v160).

- **Authenticated BFCache.** The candidate's authenticated history evidence records
  `pageshow.persisted=false`. Native authenticated BFCache admission and logout while the
  authenticated page is suspended remain unverified. The owner accepts this evidence limitation
  for v1.6.0 under Exception 3, with its privacy requirements and reopening criteria.
- **Windows Firefox competing unlock.** The owner reauthorizes the stale-dirty availability
  exception for the recorded Windows Firefox HTTPS prefix profile. The candidate suite and six
  exact reruns passed. The [VB-156C addendum](VB156C_QUALIFICATION.md#vb-156e-reassessment) preserves
  the original failure and reproduction. The candidate passes leave the historical failure's
  recurrence uncertain. Quarantine still applies. Any protected rendering, request or cookie
  mutation caused by a stale clean record remains a blocker.
- **WSL Chromium bootstrap.** The [accepted incident](#accepted-wsl-chromium-bootstrap-incident)
  retains its original failure, unresolved cause, both passing exact reruns and Exception 2's
  reopening criteria.

### Accepted WSL Chromium bootstrap incident

The candidate WSL matrix recorded a timeout in
`test_stale_protected_read_401_after_reauthentication[root-https-chromium-json-status-same_tab]`
on WSL2 Linux x86_64 kernel `6.18.58.1-microsoft-standard-WSL2` and Playwright 1.64.1
with Chromium 156.0.8078.4 rev. 1248. The first key fill timed out. The
page still displayed “Checking browser support.” Native events recorded `net::ERR_NETWORK_CHANGED`
for four modules including `spaces.js`. They recorded no `/ui/session` request. The failure preceded
the test's stale-401 scenario. A synthetic image container joined the Docker bridge about 1.7 seconds
before the module failures and left about 1 second after them. The timing does not establish cause.
The first failure trace is retained under `.agent/vb156e-wsl-traces/` with SHA-256
`eb93914810b436b95b19d97119b9b0d8d200276492d9e9f16a5f156d1e52911d`. Two independent exact-node
reruns passed in 1.67 s and 1.78 s. The owner accepted this specific incident under
[ADR 0012](adr/0012-vb-156b-qualification-amendment.md#vb-156e-owner-disposition-of-the-wsl-chromium-incident).
The matrix retains its one failure and the cause remains unresolved.

| Retained local artifact | SHA-256 |
| --- | --- |
| `vb156e-wsl-browser.xml` | `21d61de4a2e19faa6fd8112c889025fe632645af11259a2032caad0a14dbdaf2` |
| `vb156e-wsl-chromium-bootstrap-events.json` | `8a437a1685024321c467d7afd27870e06c8e287ce1bf877a9b6ec3f33e9fe370` |
| `vb156e-wsl-401-probe.log` (both exact reruns) | `5e2f25ed6f17bd862b03e5cfa13febe2323b546730958624407165f73d06b8fc` |

## Linux watcher CI history

Historical parallel Linux CI failed in
`test_original_close_between_read_unlock_and_parse_fences_buffer`
([run 46022689828](https://github.com/mrtrollex/VaultBridge/actions/runs/46022689828)),
`test_child_removed_after_native_registration_retires_partial_watch`
([run 46042725204](https://github.com/mrtrollex/VaultBridge/actions/runs/46042725204)) and
`test_concurrent_child_churn_and_shutdown_remain_safe[False]`
([run 46119169103](https://github.com/mrtrollex/VaultBridge/actions/runs/46119169103)).
These failures concern the native watcher and its tests. The later merged baseline CI passed.
This history leaves Linux watcher stability open and requires observing exact-source CI for the
release. VB-156E makes no watcher, test scheduling or CI changes.

Publication, practical testing on an installed TrueNAS digest and catalog delivery each require
their own evidence. See [v1.6.0 release preparation](V160_RELEASE_NOTES.md#release-gates).
