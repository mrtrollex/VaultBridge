"""Record native VB-161B test results against exact application and test bytes."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SUITES = (
    "test_vb161b_runtime", "test_semantic_repository", "test_space_runtime", "test_space_runtime_cleanup",
    "test_space_runtime_source_binding", "test_space_runtime_offline_cleanup", "test_shared_watcher_integrity_repairs",
    "test_shared_watcher_subtree_repairs", "test_public_space_composition", "test_authorized_write_adapters",
    "test_cli", "test_cli_knowledge_hygiene", "test_mcp_note_sections", "test_mcp_read_notes",
    "test_mcp_output_schema_compatibility", "test_named_dashboard", "test_quick_capture",
)
REMEDIATION_SUITES = (
    "test_vb161b_runtime", "test_api_knowledge_hygiene", "test_cli_knowledge_hygiene",
    "test_mcp_knowledge_hygiene", "test_public_space_composition",
    "test_space_runtime", "test_space_runtime_cleanup", "test_semantic_resources",
    "test_shared_filesystem_watcher", "test_shared_watcher_transition_repairs",
    "test_shared_watcher_native_disposal_repairs", "test_shared_watcher_lifecycle_repairs",
    "test_shared_watcher_windows_departures",
)
CACHE_REMEDIATION_TESTS = (
    "tests/test_vb161b_runtime.py::test_inaccessible_preferred_cache_falls_back_to_verified_secondary",
    "tests/test_vb161b_runtime.py::test_unwritable_preferred_cache_falls_back_to_verified_secondary",
    "tests/test_semantic_resources.py",
)


def inventory():
    files = sorted(path for directory in ("app", "tests") for path in (ROOT / directory).rglob("*.py"))
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\x00" + hashlib.sha256(path.read_bytes()).digest())
    return {"files": len(files), "sha256": digest.hexdigest()}


def qualify(output, scratch, *, remediation=False, cache_remediation=False):
    identity = inventory()
    suites = REMEDIATION_SUITES if remediation else SUITES
    targets = CACHE_REMEDIATION_TESTS if cache_remediation else tuple(f"tests/{name}.py" for name in suites)
    command = ["-m", "pytest", "-o", "addopts=", "-q", "-ra", *targets]
    started = datetime.now(UTC)
    with TemporaryDirectory(prefix="vb161b-qualification-", dir=scratch) as temporary:
        fixtures = Path(temporary)
        junit = fixtures / "result.xml"
        environment = os.environ | {"OPENBLAS_NUM_THREADS": "1", "PYTEST_ADDOPTS": ""}
        subprocess.run([sys.executable, *command, f"--basetemp={fixtures / 'pytest'}", f"--junitxml={junit}"],
                       env=environment, cwd=ROOT, check=True)
        suite = ET.parse(junit).getroot().find("testsuite")
        counts = {key: int(suite.attrib[key]) for key in ("tests", "errors", "failures", "skipped")}
        counts["passed"] = counts["tests"] - counts["errors"] - counts["failures"] - counts["skipped"]
        mounts = None
        if sys.platform == "linux" and not (remediation or cache_remediation):
            mount_command = ["unshare", "--user", "--map-root-user", "--mount", "--propagation", "private",
                             sys.executable, "-m", "tests.vb161b_mount_qualification"]
            result = subprocess.run(mount_command, check=True, stdout=subprocess.PIPE, text=True, cwd=ROOT,
                                    env=environment)
            mounts = {"command": ["python" if item == sys.executable else item for item in mount_command],
                      "results": json.loads(result.stdout)}
        filesystem = (subprocess.check_output(["stat", "-fc", "%T", fixtures], text=True).strip()
                      if sys.platform == "linux" else "native Windows")
    assert inventory() == identity, "qualification inputs changed during execution"
    result = {
        "checkout_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "application_and_test_sources": identity,
        "platform": platform.system(), "release": platform.release(), "filesystem": filesystem,
        "tools": {"python": platform.python_version(), **{item: importlib.metadata.version(item)
                  for item in ("pytest", "mcp", "fastembed", "watchdog")}},
        "started_utc": started.isoformat(), "completed_utc": datetime.now(UTC).isoformat(),
        "command": ["python", *command, "--basetemp=<native scratch>/pytest", "--junitxml=<native scratch>/result.xml"],
        "pytest": counts, "native_mount_probe": mounts,
    }
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scratch", type=Path)
    focus = parser.add_mutually_exclusive_group()
    focus.add_argument("--remediation", action="store_true", help="run the three HIGH findings' affected suites")
    focus.add_argument("--cache-remediation", action="store_true", help="run the cache fallback's affected tests")
    args = parser.parse_args()
    qualify(args.output, args.scratch, remediation=args.remediation, cache_remediation=args.cache_remediation)
