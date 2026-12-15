# ADR 0014 — Windows desktop owner

Accepted for VB-163E by owner direction, 2026-12-14.

An explicitly selected per-user desktop installation runs one manually launched
tray process. It holds exclusive write ownership in confirmed private storage
before composing the [ADR 0013](0013-vaultbridge-v2-product-architecture.md)
runtime. The single confirmed default space allows reads only, without indexing,
watching, model downloads, HTTP or capture. Each local stdio relay connects to
a separate MCP SDK session borrowing that runtime's operations. Relays cannot
start a runtime. Existing lightweight and server entry points keep their meaning.

Use local Windows named pipes with a fresh name, first-instance protection,
logon SID access control and bounded overlapped I/O. Verify kernel-reported
peers against user, logon, session and private executable, and the server
against the generation's private owner record. Trust the ordinary Windows user,
including equivalent code running as that user. No network or elevated access.

Fence admission, stop pipe ingress, cancel and drain sessions, then shut down
the runtime before releasing ownership. Apply [ADR 0010](0010-safety-first-e6-cleanup-outcomes.md)
to incomplete cleanup. Retain uncertain owners and refuse replacement.
Relaunch is manual after exit. Forced process termination is not clean shutdown.
