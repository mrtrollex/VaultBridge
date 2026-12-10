# VB-161B HIGH review findings

This record preserves the three findings supplied for targeted remediation. Each regression failed against the
pre-remediation implementation on Windows and native WSL. The original qualification records and benchmark remain
attributed to that implementation. The benchmark measures the pre-remediation startup path and supplies the historical
comparison with v1.6.0.

| Original finding | Observed before the fix | Disposition |
| --- | --- | --- |
| **HIGH · Knowledge Hygiene dependency.** The implicit shared-runtime route resolves an obsolete legacy service dependency. | A confirmed implicit workspace returned HTTP 500 `internal_error` on the unqualified scan. | The route uses the runtime's existing `SpaceOperations` dependency and its registry-owned Hygiene service. Tests cover authentication, the unchanged response shape, and request and domain error projections. |
| **HIGH · Preferred model cache availability.** Probing the preferred `models` directory before the guarded fallback can abort application construction. | `PermissionError` from the preferred directory's metadata lookup became `invalid_configuration` before serving. | Cache path probing happens during selection under the existing fallback. The secondary cache must pass its storage and containment checks. The regression verifies that the application starts, the default becomes ready, and the backend uses the verified secondary cache. |
| **HIGH · Watcher registration failure isolation.** Workspace storage loss during registration or native arming can abort the entire serving generation. | Storage loss after partial registration, after registration returned, after partial native startup, and after native acknowledgment each aborted the lifespan. | Startup rechecks the affected binding before omitting it. Native cleanup is verified for the affected producer. Healthy producers keep their coverage and serving admission. Registration and observer failures with healthy storage still fail startup. |

The first managed run also exposed two Hygiene parity fixtures that selected the injected mock after the
dependency repair. Both fixtures now construct the application with the real scanner. Their response parity
and semantic availability assertions are unchanged.

A later managed run exposed a Windows test ordering issue. Holding the native modification of the follow-up
note until after the fake clock advanced reproduced the deferred-delivery timeout. A later marker on the same
watch now establishes that ordering before the clock advances. The SQLite assertions and timeouts are unchanged.
That run also recorded `ERR_PROXY_CONNECTION_FAILED` while Chromium loaded the test proxy's dashboard assets.
The exact browser case passed in isolation and the browser sources and test remained unchanged.

Run the affected suites with `python -m tests.vb161b_qualification --remediation --output <record.json>`.
On WSL, set `--scratch` to a directory on native Linux storage. Both records identify the same application and
test bytes. The managed review packet records the full corrected-source validation.

| Platform | Passed | Platform-specific skips |
| --- | ---: | ---: |
| [Windows](remediation-windows.json) | 631 | 51 |
| [Native WSL](remediation-wsl.json) | 648 | 34 |
