"""Compare complete MCP note sets on real stdio and loopback HTTP."""

import asyncio
import json
import logging
import math
import os
import platform
import socket
import statistics
import sys
import tempfile
import time
from contextlib import asynccontextmanager
from importlib.metadata import version
from pathlib import Path

import httpx2
import uvicorn
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client as stdio_transport
from mcp.client.streamable_http import streamable_http_client

from app.core.config import Settings
from app.main import create_app
from scripts.agent_validation import source_identity

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = "2026-07-28"
KEY = "disposable-vb160-benchmark"
RATE_ALLOWANCE = 10_000
WARMUP = 10
SAMPLES = 50


def fixtures(vault):
    corpus = {}
    for size in (4096, 16384):
        directory = vault / str(size)
        directory.mkdir(parents=True)
        contents = {}
        for index in range(1, 9):
            name = f"fixture-{index:02}.md"
            heading = f"# Fixture {index:02}\n\n"
            contents[f"{size}/{name}"] = heading + ("Sample Markdown body.\n" * size)[:size - len(heading)]
            (directory / name).write_bytes(contents[f"{size}/{name}"].encode())
        corpus[size] = contents
    return corpus


@asynccontextmanager
async def stdio_client(vault, data, log):
    env = {key: value for key, value in os.environ.items() if key not in Settings.ENVIRONMENT_VARIABLES}
    env.update(STORAGE_IDENTITY_FILE=str(data.parent / "identity.json"), VAULT_PATH=str(vault),
               SEMANTIC_DATA_PATH=str(data), RATE_LIMIT_REQUESTS=str(RATE_ALLOWANCE))
    params = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp_server"], env=env, cwd=ROOT)
    with log.open("w", encoding="utf-8") as stderr:
        async with Client(stdio_transport(params, errlog=stderr), mode=PROTOCOL) as client:
            yield client


@asynccontextmanager
async def http_client(vault, data):
    settings = Settings(vault_path=vault, semantic_data_path=data, api_key=KEY, mcp_http_enabled=True,
                        rate_limit_requests=RATE_ALLOWANCE)
    # Keep background indexing out of the transport measurement.
    settings._automatic_indexing = False
    settings.storage_identity_file = data.parent / "identity.json"
    app = create_app(settings=settings)
    logging.getLogger("vaultbridge.mcp").setLevel(logging.WARNING)
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{listener.getsockname()[1]}/mcp"
        serving = asyncio.create_task(server.serve(sockets=[listener]))
        try:
            async with asyncio.timeout(10):
                while not server.started:
                    if serving.done():
                        serving.result()
                        raise RuntimeError("HTTP benchmark server did not start")
                    await asyncio.sleep(.01)
            async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {KEY}"}) as http:
                transport = streamable_http_client(url, http_client=http, terminate_on_close=False)
                async with Client(transport, mode=PROTOCOL) as client:
                    yield client
        finally:
            server.should_exit = True
            await serving


async def timed_set(client, mode, expected):
    paths = list(expected)
    start = time.perf_counter_ns()
    if mode == "batch":
        results = [await client.call_tool("read_notes", {"paths": paths})]
    elif mode == "concurrent":
        results = await asyncio.gather(*(client.call_tool("read_note", {"path": path}) for path in paths))
    else:
        results = [await client.call_tool("read_note", {"path": path}) for path in paths]
    elapsed_ms = (time.perf_counter_ns() - start) / 1e6
    assert all(not result.is_error for result in results)
    if mode == "batch":
        payload = results[0].structured_content
        assert payload["space_id"] == "default"
        rows = payload["result"]["notes"]
        assert all(row["status"] == "ok" for row in rows)
    else:
        rows = [result.structured_content for result in results]
    assert [(row["path"], row["content"]) for row in rows] == list(expected.items())
    # Measure the received tool result fields in their compact UTF-8 form.
    # JSON-RPC, stdio newline and HTTP framing are outside this metric.
    size = sum(len(result.model_dump_json(by_alias=True, exclude_none=True).encode()) for result in results)
    return elapsed_ms, size


async def measure(client, corpus, transport, modes):
    assert "read_notes" in {tool.name for tool in (await client.list_tools()).tools}
    rows = []
    for size, contents in corpus.items():
        for count in (1, 4, 8):
            expected = dict(list(contents.items())[:count])
            samples = {mode: [] for mode in modes}
            octets = {mode: set() for mode in modes}
            for attempt in range(WARMUP + SAMPLES):
                offset = attempt % len(modes)
                for mode in modes[offset:] + modes[:offset]:
                    elapsed, payload_bytes = await timed_set(client, mode, expected)
                    if attempt >= WARMUP:
                        samples[mode].append(elapsed)
                        octets[mode].add(payload_bytes)
            for mode in modes:
                assert len(octets[mode]) == 1
                rows.append(dict(transport=transport, mode=mode, note_bytes=size, notes=count,
                                 calls=1 if mode == "batch" else count, result_bytes=octets[mode].pop(),
                                 p50_ms=round(statistics.median(samples[mode]), 3),
                                 p95_ms=round(sorted(samples[mode])[math.ceil(SAMPLES * .95) - 1], 3)))
    return rows


async def run():
    before = source_identity(ROOT)
    assert before, "source identity unavailable"
    with tempfile.TemporaryDirectory(prefix="vb160-benchmark-") as directory:
        base = Path(directory)
        vault, data = base / "vault", base / "data"
        corpus = fixtures(vault)
        from app.core.storage_identity import confirm_directory
        data.mkdir(exist_ok=True)
        (base / "identity.json").write_text(json.dumps({"version": 1, "directories": [
            confirm_directory(path, mounted=False) for path in (vault, data)]}), encoding="utf-8")
        async with stdio_client(vault, data, base / "stdio.log") as client:
            measures = await measure(client, corpus, "stdio", ("sequential", "batch"))
        async with http_client(vault, data) as client:
            measures += await measure(client, corpus, "loopback-http", ("sequential", "batch", "concurrent"))
    assert before == source_identity(ROOT), "source changed during the benchmark"
    return {"source": before, "platform": platform.platform(), "python": platform.python_version(),
            "mcp": version("mcp"), "profile": "legacy-default", "protocol": PROTOCOL,
            "warmup_sets": WARMUP, "measured_sets": SAMPLES, "results": measures}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2))
