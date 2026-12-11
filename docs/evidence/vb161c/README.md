# VB-161C qualification

The base commit is `d529b960e2d399721b574758f1f76af98ae33434` (VB-161B). The candidate application,
test and script inputs are the working changes reviewed with this evidence. The 287-file input
fingerprint is `5bc6d5cf8562e0dc5b2b81aeb4ffb46d70bd00a78a092e64b0a903f888e88d3e`.
To reproduce it, take the Git tracked and non-ignored untracked paths under `app`, `tests` and
`scripts`, plus `pyproject.toml`, `requirements.txt` and `requirements-dev.txt`. Hash each file's
actual bytes with SHA-256. Serialize the path-to-digest map as sorted compact JSON with separators
`(",", ":")` and no trailing newline, then hash that UTF-8 byte stream. The WSL run used a byte-matched
copy of these files on native ext4, outside the Windows mount.

## Focused Windows and WSL validation

```text
python -m pytest -q tests/test_local_account.py tests/test_ui.py tests/test_mcp_http.py tests/test_named_dashboard.py tests/test_vb161b_runtime.py tests/e2e/test_local_account.py --browser=chromium --tb=short
```

| Environment | Python | Playwright and Chromium | Result |
|---|---|---|---|
| Windows 10.0.26300, native NTFS | 3.12.10 | 1.63.0, Chromium 153.0.8010.12 | 163 passed in 42.386 s |
| Ubuntu WSL2 6.18.58.1, native ext4 | 3.12.15 | 1.65.2, Chromium 159.0.8154.6 | 163 passed in 14.877 s |

Both runs used pytest 8.4.2, MCP SDK 2.3.0 and FastEmbed 0.8.0. The suite exercised concurrent and
expired setup proof handling, login throttling, bounded password verification, regular and remembered
expiration, restart persistence, recovery, storage overlap and hard-link rejection, a continuity
update interrupted before commit, database replacement and in-place rollback, HTTPS and CSRF
boundaries, legacy Dashboard behavior, and REST/MCP key and authorization
compatibility. The new browser cases used disposable TLS with test-only certificate trust, a shared
browser context across tabs, both root and ASGI prefix paths, and back navigation after server logout.
An independent transport test checked the HTTPS scheme from trusted and untrusted forwarding peers.
The native WSL CLI probe exercised upgrade initialization in a pseudo-terminal, denied proof output
when redirected, recovered with a non-echoing password prompt, and verified revocation of the
previous remembered session.

The first managed run passed Chromium and the Docker and MCP checks. Its Python suite found that
the Dashboard asset inventory expected every bundled script under the legacy or named Dashboard
paths. The revised test verifies the account-only script on its HTTPS route and checks denial from
the legacy asset route and when account HTTPS is unconfigured.

## Password verification alongside indexing

[Raw measurements](benchmark.json) record three fresh processes per mode on the same AMD Ryzen 5
7600X WSL2 host, constrained to two logical CPUs on distinct cores and a 1 GiB memory cgroup.
The benchmark ran the production scheduler and ONNX CPU provider on 96 generated Markdown notes
using cached BAAI/bge-small-en-v1.5 (FastEmbed 0.8.0). Run the following from the source directory
for each of `auth`, `index` and `mixed`, using a prewarmed model cache.

The raw benchmark fingerprint precedes the asset inventory test correction. The application and
benchmark script bytes are identical across those two fingerprints.

```bash
systemd-run --user --scope --quiet -p MemoryMax=1G taskset -c 0,2 \
  python -m scripts.benchmark_account_auth mixed "$HOME/.cache/vb161c-model"
```

| Mode | Password hash wall time | Index elapsed | Sampled process RSS increase |
|---|---:|---:|---:|
| Authentication only | 54–64 ms | — | 1.10–1.17 MiB |
| Indexing only | — | 2.06–2.43 s | 10.48 MiB |
| Authentication during indexing | 153–174 ms | 2.15–2.93 s | 11.42–11.50 MiB |

The per-run median for nine serial PBKDF2 hashes was 52.7–55.3 ms. In every six-request login burst,
two reached verification and returned 401 for incorrect passwords. Four returned 429. In each
mixed run both hashes overlapped actual embedding calls and all 96 notes reached ready coverage.
RSS is the process-wide peak sampled every five milliseconds above the warm baseline. It includes
request threads and SQLite as well as password hashing. The measurements apply to the stated
processor, memory constraint, embedding model and generated vault.
