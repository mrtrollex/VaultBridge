# VB-033 focused qualification

Native Windows passed 130 tests with 3 skips. Native WSL2 Linux passed
133 tests with 0 skips. Both runs used synthetic vaults on their native
filesystems and matched the same HEAD, Git-visible delta, tracked bytes and complete input digest
before and after pytest.

The VB-033 tests exercise the public stdio and Streamable HTTP tools and native replacement
primitives. The empty-list regressions verify that an empty list item cannot supply an edit
target or make a preserved heading nested through a replacement. The Windows run tested
reparse-point refusal using a native junction. Its three
skips are existing VB-160 batch-read cases that require Windows symlink creation. Those cases
ran on WSL. The focused run also checks unchanged MCP discovery and semantic heading behavior.

The [source and run records](qualification.json) retain the exact test commands, environments,
timing, skips and input digests. Source snapshots precede the addition of this evidence directory.
