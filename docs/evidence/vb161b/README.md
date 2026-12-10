# VB-161B qualification

The two native test records bind the runs to the same application and test bytes. The digest covers all `.py` files
under `app/` and `tests/`, ordered by relative path, using the procedure in `tests/vb161b_qualification.py`.
Windows tests used native Windows storage. WSL used native Linux storage for the fixtures. The WSL bind-mount probe
ran in a private mount namespace. It checked the read-only mount with a separate writable index, unmount and remount,
placeholder and replacement rejection, and overlapping bind aliases. Both suites include the stopped-index rebuild
and rollback rehearsal, the compatible warm index, REST/MCP/CLI behavior, and watcher and lifecycle cases.

The Windows startup measurement used five fresh processes for each revision and the same 64-note warm SQLite fixture
seeded by the `v1.6.0` tag. The measurement starts just before importing and constructing the application and ends
when its HTTP lifespan has admitted requests. Peak process working set is sampled after readiness and a health read.
Both revisions used the same deterministic in-process embedding backend. These figures characterize application and
SQLite startup on this host. ONNX model load, model download and appliance performance are outside the measurement.

| Source | Median startup | Median peak working set | Unchanged-note embeddings per startup |
| --- | ---: | ---: | ---: |
| v1.6.0 | 500.28 ms | 86.23 MiB | 0 |
| VB-161B | 498.88 ms | 87.59 MiB | 0 |

The Windows startup samples and native test results are in the adjacent JSON records. The test scripts use disposable
Markdown and index fixtures. They do not use an installed TrueNAS app or exercise a host reboot.
