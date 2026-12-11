# VB-161C review dispositions

The two MEDIUM findings were confirmed and corrected on the VB-161C branch, based on
`d529b960e2d399721b574758f1f76af98ae33434`. The corrected 287-file application, test and script
fingerprint is `67ca8ad28b2f6f643d700f980d093112e27fcb1ac3224833a1c3bb0a2a15125b`, using the
[original fingerprint method](README.md). The evidence manifest also binds the corrected operator guide.

## MEDIUM 1 · Stopped-service restoration

The former procedure described preserving the main database before replacement. The store rejects
leftover WAL and SHM files, and SQLite can apply a stale hot rollback journal to a replacement
database. The corrected [operator procedure](../../VB161C_ACCOUNT.md#restore-a-standalone-backup)
preserves the main file and its sidecars as a set, verifies that their live names are clear, and
stages a verified standalone backup. Continuity stays in its configured location and authorized
local recovery must complete before service resumes.

Two disposable rehearsals used a bounded SQLite subprocess that exited with a hot rollback journal
or with real WAL and SHM files. The test preserved every file byte-for-byte, checked the cleared
location, restored an integrity-checked backup, and verified that the continuity record closed
access before recovery. The recovery operation invalidated remembered sessions from the backup and
the newer live database. The old password was denied and the new password could sign in.

## MEDIUM 2 · Password-change allowance

Before correction, the seventh same-origin password-change request without a session returned
429 after the preceding six requests consumed the shared allowance. The route now verifies the
session-bound CSRF token and confirms a live session without renewing it before consulting the
existing password-change limiter. Body and request admission bounds, setup and login throttling,
the password-hash semaphore and the transactional session checks around reauthentication still apply.

The regression sends seven requests each with a missing session, a nonexistent session with a
matching CSRF token, an expired session with a matching CSRF token, and a live session with a wrong
CSRF token. Every request returns the authentication denial. In the same application instance,
the first six authenticated attempts reach password verification and the seventh returns 429
with `Retry-After`.

## Focused validation and retained evidence

```text
python -m pytest -q tests/test_local_account.py tests/test_ui.py tests/e2e/test_local_account.py --browser=chromium --tb=short
```

| Environment | Python | Playwright and Chromium | Result |
|---|---|---|---|
| Windows 10.0.26300, native NTFS | 3.12.10 | 1.63.0, Chromium 153.0.8010.12 | 54 passed in 29.924 s |
| Ubuntu WSL2 6.18.58.1, native ext4 | 3.12.15 | 1.65.2, Chromium 159.0.8154.6 | 54 passed in 10.508 s |

Both used pytest 8.4.2. The native WSL input copy matched the Windows fingerprint. The
[original qualification](README.md) and [benchmark](benchmark.json) retain their measured source
and apply to the unaffected behavior they exercised. The benchmark figures use sampled
process-wide RSS above the warm baseline. Its raw per-process high-water RSS observations are a
separate measure, and neither field attributes memory to individual password hashes.
