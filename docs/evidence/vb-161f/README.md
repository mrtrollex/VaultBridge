# VB-161F consolidation evidence

The source is an uncommitted delta from the HEAD recorded in qualification.json.
The two focused runs use the same raw source digest. Enumerate existing tracked and
nonignored untracked files with `git ls-files -co --exclude-standard` under the input
paths in qualification.json. Hash each file's raw bytes with SHA-256, then hash the
UTF-8 JSON object mapping slash paths to lowercase hex hashes with sorted keys and
compact separators. Windows ran in place. WSL ran on a verified copy under the Linux
home directory. Both compared hashes again after pytest. The managed completion
record and review packet separately cover the complete checkout including this evidence.

## Inventory and behavior

| Removed | Retained behavior and checks |
| --- | --- |
| Alternate FastAPI application, legacy lifespan and raw owner injection | One SpaceRuntime generation with shared MCP HTTP ingress. test_public_space_composition, test_health and test_api exercise startup, shutdown, readiness, exceptions, aliases, writes and isolation. Recovery-only routes expose liveness and unavailable readiness without acquiring owners. |
| BackgroundSemanticIndexer, dedicated watcher and semantic facade | Shared scheduler, watcher and interpreter tests exercise coalescing, repair, shutdown and targeted work. test_semantic_search_service exercises concurrent reads and transactional persistence. Evaluation fixtures live under tests/eval. |
| Duplicate CLI and MCP service composition | test_cli, test_mcp_server, test_mcp_http and scoped policy tests exercise unqualified and explicit routing, resource profiles, authorized writes, containment and transport boundaries. The local named image verifier compares complete synthetic vault bytes through restart, capture, replay and promotion. |
| Two Dashboard entry pages, old scripts, stylesheet, signed sessions and write grants | test_admin_library, test_local_account and test_named_dashboard exercise retired paths and cookies, no-store, CSP, CSRF, read scope, denial and retry invariants. Chromium exercises Deep Ocean, session transitions, proxy navigation, workspace selection, capture and actual extension handoff. Old shell selectors, key renewal and grant timers have no successor. |
| Legacy configuration as an active override | Initial environment and version-1 import, implicit default, old machine ceilings, previous keys, explicit disables and host controls remain. test_workspace_settings and test_vb161b_runtime cover activation, recovery and storage identity. test_truenas_package renders fresh, read-only, watcher, MCP and upgrade inputs using library 2.3.22. |

Compatibility REST aliases, unqualified responses, versioned provenance, stdio OS trust,
explicit scope adapters and implicit maintenance commands remain. They delegate to scoped
operations or bounded maintenance resources. No legacy worker runs alongside the scheduler.
Searches for the old Python imports, worker names, session and asset URLs in app, tests,
workflows and active scripts left negative probes and historical release references.
Historical ADRs, release scripts and prior evidence retain their original context.

## Descriptive measurements

Compare the HEAD archive with the Git-visible working files. Count physical lines including
blanks, and Python test definitions matching an optional async prefix and `def test_`.
These counts do not measure assertions or collected parameterizations.

| Measure | Before | After |
| --- | ---: | ---: |
| app Python files | 91 | 85 |
| app Python lines | 28475 | 26530 |
| app JS, CSS and HTML files | 25 | 13 |
| app JS, CSS and HTML lines | 7733 | 3519 |
| tests Python test definitions | 2012 | 1820 |

## Scope and reruns

Early development runs identified old injected-owner fixtures, a missing clip replacement
confirmation, an incomplete Linux copy missing the historical runbook, stale MCP tool
expectations and host access to private capture files. The first managed run then found four exported CLI
runners raising TypeError for removed injection keywords. The rejection-only compatibility
path now returns the prior invalid_configuration result before composition. The original
four assertions are unchanged and included in both final focused runs. The commands include
the runbook and preserve the capture byte assertions under the native non-root bind owner.
The four Windows skips are existing symlink privilege guards. The same cases run on Linux.
The TrueNAS sample needs its service env_file in addition to Compose interpolation.
The render check uses an isolated copy with the example as .env.

Local container verification uses `docker build -t vaultbridge:vb161f-local .` and
`scripts/verify_named_image.py --local-image vaultbridge:vb161f-local` with expected
version 1.6.0 and base revision. It exercises local mechanics with semantic indexing
disabled. The image ID is local, with no registry provenance claim. For the mount probe
run the following from the repository under a non-root Linux user with Docker access.
It uses disposable synthetic storage and never prints a setup proof.

```bash
set -eu
image=vaultbridge:vb161f-local
docker run --rm --cap-drop ALL "$image" python -c 'import os;assert (os.getuid(),os.getgid())==(568,568) and os.access("/data/huggingface",os.W_OK) and not os.getenv("FORWARDED_ALLOW_IPS")'
echo "image uid gid cache trust passed"
d=$(mktemp -d)
mkdir -m 700 "$d"/{state,continuity,vault,data}
echo synthetic > "$d/vault/check.md"
run_probe() {
docker run --rm -i --cap-drop ALL --user "$(id -u):$(id -g)" -v "$d/vault:/vault:ro" -v "$d/data:/data" -v "$d/state:/state" -v "$d/continuity:/continuity" -e VAULT_PATH=/vault -e APP_STATE_PATH=/state -e APP_STATE_GUARD_PATH=/continuity -e ACCOUNT_HTTPS_ORIGIN=https://vaultbridge.example.test "$image" python - "$1" <<'PY'
from app.services.account_state import AccountStore
from app.core.config import Settings
from pathlib import Path
import os, sys, errno
assert os.getuid()
try:
    Path("/vault/test").touch()
except OSError as e:
    assert e.errno == errno.EROFS
else:
    raise AssertionError
assert Path("/vault/check.md").read_bytes()==b"synthetic\n"
Path("/data/huggingface").mkdir(exist_ok=True)
store=AccountStore(Settings.from_env())
assert store.issue_proof("fresh" if sys.argv[1]=="1" else None)
assert store.database.stat().st_mode & 0o077 == store.guard.stat().st_mode & 0o077 == 0
PY
}
run_probe 1
run_probe 2
test "$(stat -c %a "$d/state")" = 700
test "$(stat -c %a "$d/continuity")" = 700
echo "nonroot readonly vault, state, guard, private files and replacement passed"
docker compose --env-file .env.example config --quiet
cp .env.truenas.example "$d/.env"
cp compose.truenas.yml "$d/"
docker compose -f "$d/compose.truenas.yml" --env-file "$d/.env" config --quiet
echo "compose passed"
```

This evidence does not establish a release, a downloaded embedding model, installed
TrueNAS behavior, a production proxy configuration, a production rollout or remote CI.
The upstream source inspected before editing was truenas/apps at
ca83c6a5a95b0825d1431d02cde121bfaedeb645, package 1.0.16. The retained
upstream image pin is for template preparation only.
