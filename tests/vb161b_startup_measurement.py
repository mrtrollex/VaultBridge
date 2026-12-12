"""Measure fresh serving processes against the same warm v1.6.0 fixture."""

import argparse
import ctypes
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def peak_memory_mib():
    if os.name == "nt":
        class Counters(ctypes.Structure):
            _fields_ = [("size", ctypes.c_uint32), ("faults", ctypes.c_uint32), ("memory", ctypes.c_size_t * 8)]

        counters = Counters()
        counters.size = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.WinDLL("psapi")
        if not psapi.GetProcessMemoryInfo(ctypes.c_void_p(kernel.GetCurrentProcess()),
                                          ctypes.byref(counters), counters.size):
            raise OSError("Peak working-set observation failed")
        return counters.memory[0] / (1024 * 1024)
    import resource

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def worker(mode):
    import numpy as np
    from fastapi.testclient import TestClient

    from app.core.config import Settings
    from app.services import semantic_resources, semantic_search

    class FixtureBackend:
        calls = 0

        def __init__(self, *_args, **_kwargs):
            pass

        def resolve_embedding_fingerprint(self):
            return "embedding-v1:" + "8" * 64

        def invalidate_embedding_compatibility_cache(self):
            pass

        def embed(self, texts):
            FixtureBackend.calls += len(texts)
            return [np.array([1.0, 0.0], dtype=np.float32) for _ in texts]

    semantic_resources.FastEmbedder = semantic_search.FastEmbedder = FixtureBackend
    if mode == "seed":
        from tests.eval.semantic_fixture import semantic_search_service_from_settings
        semantic_search_service_from_settings(Settings.from_env()).sync()
        return None

    start = time.perf_counter()
    from app.main import app

    with TestClient(app) as client:
        startup_ms = (time.perf_counter() - start) * 1000
        runtime = getattr(app.state, "space_runtime", None)
        if runtime is None:
            app.state.semantic_indexer.wait(timeout=30)
        else:
            runtime.scheduler.wait(timeout=30)
        assert client.get("/health/ready").json() == {"ready": True}
        assert client.get("/health").json()["indexed_notes"] == 64
        assert FixtureBackend.calls == 0
        return {"startup_ms": round(startup_ms, 2), "peak_memory_mib": round(peak_memory_mib(), 2),
                "unchanged_note_embeddings": FixtureBackend.calls}


def git(*arguments):
    return subprocess.check_output(["git", *arguments], cwd=REPO, text=True).strip()


def measure(destination, *, repetitions, scratch=None):
    from tests.storage_confirmation import confirmed_storage

    with tempfile.TemporaryDirectory(prefix="vb161b-startup-", dir=scratch) as temporary:
        root = Path(temporary)
        archive = root / "release.zip"
        subprocess.run(["git", "archive", "--format=zip", "--output", archive, "v1.6.0", "app"],
                       cwd=REPO, check=True)
        release = root / "release"
        with zipfile.ZipFile(archive) as stored:
            stored.extractall(release)
        vault, index = root / "vault", root / "index"
        vault.mkdir()
        index.mkdir()
        for number in range(64):
            (vault / f"Note-{number:02}.md").write_text(f"# Fixture {number}\n\nIndependent Markdown corpus.\n" * 8,
                                                        encoding="utf-8")
        receipt = confirmed_storage(root / "storage.json", vault, index)
        from app.core.config import Settings

        environment = {key: value for key, value in os.environ.items() if key not in Settings.ENVIRONMENT_VARIABLES}
        environment.update(VAULT_PATH=str(vault), SEMANTIC_DATA_PATH=str(index), STORAGE_IDENTITY_FILE=str(receipt),
                           SEMANTIC_MODEL="vb161b-fixture-model", OPENBLAS_NUM_THREADS="1")

        def run(source, mode):
            result = subprocess.run([sys.executable, __file__, "--worker", mode], cwd=source,
                                    capture_output=True, env=environment | {"PYTHONPATH": str(source)})
            if result.returncode:
                raise RuntimeError(f"{source.name} {mode} failed\n{result.stderr.decode(errors='replace')}")
            return json.loads(result.stdout)

        run(release, "seed")
        db = index / "semantic-index.sqlite3"
        seed = db.read_bytes()
        samples = {"v1.6.0": [], "VB-161B": []}
        for repetition in range(repetitions):
            for name, source in (("v1.6.0", release), ("VB-161B", REPO)):
                sample_index = root / f"{name}-{repetition}"
                sample_index.mkdir()
                (sample_index / db.name).write_bytes(seed)
                confirmed_storage(receipt, vault, sample_index)
                environment["SEMANTIC_DATA_PATH"] = str(sample_index)
                samples[name].append(run(source, "sample"))
        medians = {name: {key: statistics.median(sample[key] for sample in values) for key in values[0]}
                   for name, values in samples.items()}
        report = {
            "baseline_commit": git("rev-parse", "v1.6.0^{commit}"), "candidate_head": git("rev-parse", "HEAD"),
            "candidate_app_sha256": {path.relative_to(REPO).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                                     for path in sorted((REPO / "app").rglob("*.py"))},
            "platform": platform.system(), "release": platform.release(), "python": platform.python_version(),
            "storage_fixture": "64 Markdown notes, release-generated warm index, deterministic CPU fixture embedder",
            "samples": samples, "medians": medians,
        }
        destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", choices=("seed", "sample"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(args.worker)))
    else:
        measure(args.output, repetitions=args.repetitions, scratch=args.scratch)
