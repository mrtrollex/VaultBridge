# VB-161E targeted review dispositions

The repair covers three browser findings. The administrator endpoints, machine authentication,
legacy grant flow, Deep Ocean layout and visual assets are unchanged.

## Reproduction on the reviewed application

The original managed run was `359fda36-9607-4f32-b273-4caa6a4d87a4`. Before changing the three
controllers, the Windows Chromium regressions reported five failures and one passing activation
control. The expiry, rejected mutation and delayed provisioning cases all retained a visible
management panel. The search request contained default instead of research. The capture adapter
returned HTTP 413 with request_too_large, but the client reported an unknown outcome.
Several failing cases also reported disposable TLS server shutdown errors. The test process was
stopped after it printed the failure summary. The original log is retained locally under
`.agent/vb161e-before-repair/regressions.log`.

## Corrections and regression coverage

- **HIGH — Management session lifecycle.** Settings and Integrations now arm a deadline from
  the start of the status request and the returned expires_in. A refreshed session replaces the
  old timer. Expiry and authentication rejection clear the key, credentials, configuration,
  draft and CSRF state. A generation check prevents late results from restoring them. Only an
  explicit pending refresh can trigger revalidation after a mutation. The management test in
  `tests/e2e/test_local_account.py` advances the browser clock, delays a real provisioning
  response past expiry, removes the session cookie before activation and checks renewed status.
- **MEDIUM — Search scope.** Mode changes carry the checked workspace IDs through the existing
  search render. The available workspace list still determines which IDs can be submitted.
  The explicit destinations test in `tests/e2e/test_admin_library.py` verifies the actual literal,
  semantic and automatic literal requests while navigation stays on default.
- **MEDIUM — Capture size.** The administrator flow accepts the exact HTTP 413 request_too_large
  error as a confirmed rejection. The library browser test checks both real size errors, the
  retained editable draft, a single explicit corrected save and the existing unknown-outcome
  lock. Only the unknown response is injected.

## Evidence attribution

[Repair qualification](remediation-qualification.json) records the affected Windows and native
WSL tests using the digest method in [the original qualification notes](README.md). The managed
report and review packet bind the complete corrected checkout. The [earlier runs](qualification.json)
and all 18 screenshots remain original-source evidence for the unchanged visual design. They
are not rerenders of this repair.

The original mixed-order event-loop failures and ordered reruns remain in the earlier records.
An earlier WSL launcher preflight failed on a trailing carriage return, corrected by using LF.
Managed run `099772cb-1fea-4d65-bb14-ec8fffcdc25e` failed when Docker's legacy builder tried
to read an unrelated restricted file in the ignored context. Its subsequent smoke tests could
not qualify that build. The successful original run above used Buildx, also used for this repair.
