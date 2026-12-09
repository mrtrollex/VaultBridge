# VB-160 qualification

## Focused transport and policy checks

| Environment | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| Windows 11 | 59 | 0 | 1 |
| Native Ubuntu WSL2 | 60 | 0 | 0 |

Both runs used the real stdio entry point, both supported Streamable HTTP protocol paths,
the legacy and named compositions, and the write-enabled and read-only inventory matrix.
The Windows process could not create symlinks. The contained-alias and escape test that
skipped there ran and passed with native Linux temporary vaults.

The [focused records](qualification.json) give the commands, timestamps, outcomes, and
before/after source identities. WSL ran in a native Linux checkout populated with the exact
Windows input bytes. The two checkouts had the same HEAD and raw tracked source digest.
Their Git-visible digests differed. The portable comparison also covered nonignored
untracked inputs. It hashed sorted repository-relative UTF-8 paths, each followed by a NUL
and its binary file SHA-256. All 667 input paths had matching aggregate
digest `f3b7a3f4ceff2c9826120b8322cf76d4d97b93257415544eefed573399b6e92b`. The focus runs measured source before including
these evidence files. The focused record gives per-file hashes for the changed inputs.

## Benchmark

Run `python -m scripts.benchmark_mcp_read_notes` from the repository root with the development
environment active. The [full measurements](benchmark.json) record 50 timed sets after
10 warm-ups per mode and configuration. The client verified each returned path and content
against the synthetic corpus. The benchmark preceded the correction to the historical
v1.5.0 inventory test. The changed-file hashes and the reconstructed earlier tracked
digest verify that only that test differs between the measured and qualified inputs.
The HTTP comparison uses real TCP loopback, with the HTTP
server and client in the benchmark process. Stdio runs a separate real server process.
The HTTP background indexer uses a no-op sync so embedding/indexing work stays out of
the measurement. The byte metric counts compact, normalized SDK result serialization.
Actual wire bytes were outside this measurement.

| Transport | Bytes per note | Mode | Calls | Normalized result bytes | Median ms | p95 ms |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| stdio | 4096 | sequential | 8 | 74496 | 15.51 | 18.98 |
| stdio | 4096 | batch | 1 | 71226 | 34.346 | 44.882 |
| stdio | 16384 | sequential | 8 | 284552 | 17.042 | 19.326 |
| stdio | 16384 | batch | 1 | 281266 | 43.883 | 51.213 |
| loopback-http | 4096 | sequential | 8 | 74496 | 65.844 | 123.837 |
| loopback-http | 4096 | batch | 1 | 71226 | 41.263 | 56.67 |
| loopback-http | 4096 | concurrent | 8 | 74496 | 64.044 | 129.827 |
| loopback-http | 16384 | sequential | 8 | 284552 | 67.005 | 114.414 |
| loopback-http | 16384 | batch | 1 | 281266 | 45.076 | 52.013 |
| loopback-http | 16384 | concurrent | 8 | 284552 | 63.149 | 116.575 |

The batch reduces the MCP invocation count from eight to one for these sets. In this
Windows loopback run, the eight-note HTTP batch had a lower median than either HTTP
baseline. Stdio batches took longer than sequential stdio calls in these measurements.
These results cover warmed synthetic reads on one Windows machine.

## Independent review remediation

See the [three finding dispositions](review-remediation.md) and the [remediation qualification](remediation.json).
