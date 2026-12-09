# VB-160 independent review remediation

The findings below retain the original concerns as supplied in the owner’s remediation decision.
The [implementation qualification and benchmark](README.md) remain historical evidence.

| Original finding | Disposition |
| --- | --- |
| A symlink loop can abort the entire batch. | Fixed. Native WSL reproduced `internal_error` through stdio and Streamable HTTP. The batch-only verified read now recognizes Python 3.12 pathlib's specific symlink-loop failure and projects it as `note_unavailable`. The next note is still returned. An unrelated resolver `RuntimeError` continues to fail the batch. |
| Exact-path verification can scan large directories. | Accepted limitation. Exact-spelling checks inspect directory entries lazily until the matching spelling or exhaustion, both before and after the pinned read. Work can grow linearly with the entries visited in each directory component, and multiple paths can revisit directories. Direct path lookup or file identity alone cannot verify stored spelling on case-insensitive filesystems. The existing spelling, containment and pinned-open checks are retained. |
| The benchmark byte metric does not measure transport bytes. | Accepted limitation. The metric counts normalized SDK result serialization. The benchmark implementation, recorded byte values, latency measurements and conclusions are retained. |

The [focused results](remediation.json) record the exact input bytes and outcomes for Windows and native WSL.
