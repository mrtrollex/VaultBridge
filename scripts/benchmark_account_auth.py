"""Measure local authentication and real CPU indexing on Linux with a cached model.

Run as python -m scripts.benchmark_account_auth MODE CACHE from the repository root.
Caches can be prepared with FastEmbed 0.8.0 for BAAI/bge-small-en-v1.5.
"""

import argparse
import json
import logging
import os
import platform
import resource
import shutil
import statistics
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Event, Thread
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.storage_identity import confirm_directory
from app.main import create_app
from app.services import account_state
from app.services.knowledge_spaces import DEFAULT_SPACE_ID
from app.services.semantic_search import FastEmbedder

MODEL = "BAAI/bge-small-en-v1.5"
ORIGIN = "https://benchmark.example.test"
USERNAME = "benchmark"
PASSWORD = "disposable benchmark passphrase"
MARKER = {"X-VaultBridge-Account-Request": "1"}
API = "/ui/account/api/"
NOTES = 96


def rss_kib():
    return int(next(line.split()[1] for line in Path("/proc/self/status").read_text().splitlines()
                    if line.startswith("VmRSS:")))


class ResidentMemory:
    def __enter__(self):
        self.baseline = self.peak = rss_kib()
        self.done = Event()
        self.sampler = Thread(target=self._sample)
        self.sampler.start()
        return self

    def _sample(self):
        while not self.done.wait(0.005):
            self.peak = max(self.peak, rss_kib())

    def __exit__(self, *_):
        self.done.set()
        self.sampler.join()


def measure(mode, model_cache, root):
    for directory in ("vault", "index", "state", "guard"):
        (root / directory).mkdir()
    vault, index = root / "vault", root / "index"
    if mode != "auth":
        shutil.copytree(model_cache, index / "models", dirs_exist_ok=True)
    receipts = [confirm_directory(path, mounted=False) for path in (vault, index)]
    receipt = root / "storage.json"
    receipt.write_text(json.dumps({"version": 1, "directories": receipts}), encoding="utf-8")
    settings = Settings(
        vault_path=vault, semantic_data_path=index, storage_identity_file=receipt,
        app_state_path=root / "state", app_state_guard_path=root / "guard", account_https_origin=ORIGIN,
        semantic_model=MODEL, semantic_embed_batch_size=8,
    )
    store = account_state.AccountStore(settings)
    store.claim(store.issue_proof("fresh"), USERNAME, PASSWORD.encode())
    available = Event()
    embedding_calls, hashes = [], []
    original_embed, original_hash = FastEmbedder.embed, account_state._hash

    def embed(self, texts):
        begin = time.perf_counter()
        available.set()
        try:
            return original_embed(self, texts)
        finally:
            embedding_calls.append((begin, time.perf_counter()))

    def password_hash(password, salt):
        begin = time.perf_counter()
        try:
            return original_hash(password, salt)
        finally:
            hashes.append((begin, time.perf_counter()))

    app = create_app(settings=settings)
    runtime = app.state.space_runtime
    with TestClient(app, base_url=ORIGIN) as client:
        runtime.scheduler.wait(30)
        if mode != "auth":
            # Warm the real model before measuring contention on a running host.
            runtime.resource.embed(["Warm model before the measured index workload."])
        high_water_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        begin_index = None
        statuses = []
        with (
            patch.object(FastEmbedder, "embed", embed),
            patch.object(account_state, "_hash", password_hash),
            ResidentMemory() as resident,
            ThreadPoolExecutor(1) as index_waiter,
        ):
            if mode != "auth":
                for number in range(NOTES):
                    body = f"# Fixture {number}\n" + "\n".join(
                        f"Observation {line} of scenario {number} records the soil sample and growth rate."
                        for line in range(14)
                    )
                    (vault / f"note-{number:03}.md").write_text(body, encoding="utf-8")
                scheduler = runtime.registry._binding(DEFAULT_SPACE_ID)._owners.scheduler
                begin_index = time.perf_counter()
                scheduler.request_full_sync()

                def wait_for_index():
                    runtime.scheduler.wait(90)
                    return time.perf_counter() - begin_index

                index_result = index_waiter.submit(wait_for_index)
                if not available.wait(15):
                    raise RuntimeError("The semantic indexer did not start embedding")
            if mode != "index":
                challenge = client.get(API + "status", headers=MARKER).json()["csrf"]
                headers = {**MARKER, "Origin": ORIGIN, "X-VaultBridge-Account-CSRF": challenge}
                body = {"username": USERNAME, "password": "intentionally incorrect", "remember": False}
                burst = Barrier(6)

                def attempt(_):
                    burst.wait(5)
                    return client.post(API + "login", headers=headers, json=body).status_code

                with ThreadPoolExecutor(6) as pool:
                    statuses = sorted(pool.map(attempt, range(6)))
                if statuses != [401, 401, 429, 429, 429, 429]:
                    raise RuntimeError(f"Unexpected login burst results {statuses}")
            index_seconds = None if begin_index is None else index_result.result()
        health = client.get("/health").json()
        if mode != "auth" and (health["indexed_notes"] != NOTES or not health["semantic_index_ready"]):
            raise RuntimeError("Semantic index did not reach the expected coverage")
        overlaps = sum(any(start < end_embed and end > begin_embed for begin_embed, end_embed in embedding_calls)
                       for start, end in hashes)
        if mode == "mixed" and overlaps != 2:
            raise RuntimeError("Both hashes must overlap actual embedding calls")
        return {
            "mode": mode,
            "cpu_affinity": len(os.sched_getaffinity(0)),
            "os_release": platform.release(),
            "python": platform.python_version(),
            "hash_rounds": account_state.HASH_ROUNDS,
            "hash_wall_ms": [round((end - start) * 1000, 2) for start, end in hashes],
            "login_http_statuses": statuses,
            "hashes_overlapping_embeddings": overlaps,
            "indexed_notes": health["indexed_notes"],
            "embedding_calls": len(embedding_calls),
            "index_seconds": index_seconds,
            "baseline_rss_kib": resident.baseline,
            "sampled_peak_rss_kib": resident.peak,
            "pre_measurement_high_water_rss_kib": high_water_before,
            "post_measurement_high_water_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("auth", "index", "mixed"))
    parser.add_argument("model_cache", type=Path)
    args = parser.parse_args()
    logging.getLogger("vaultbridge.http").setLevel(logging.WARNING)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    with tempfile.TemporaryDirectory(prefix="vaultbridge-account-measure-") as directory:
        result = measure(args.mode, args.model_cache, Path(directory))
    samples = []
    for _ in range(9):
        start = time.perf_counter()
        account_state._hash(PASSWORD.encode(), bytes(16))
        samples.append(round((time.perf_counter() - start) * 1000, 2))
    result["serial_hash_wall_ms"] = {"median": statistics.median(samples), "max": max(samples)}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
