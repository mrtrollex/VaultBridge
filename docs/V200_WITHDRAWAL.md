# Withdrawing v2.0.0 from recommended distribution

**Plan only.** Wait for [v1.7.0 qualification](RELEASE_CHECKLIST.md#v170-development)
and explicit publication approval. Before proceeding, compare GitHub Latest and live
GHCR digests with the [v2.0.0 record](RELEASE_CHECKLIST.md#tag-readback). Warn users tracking `:1`
or `:latest` to pin their existing digest pending migration checks. An unchanged
v1.6.0 installation has not been verified with v1.7.0.

1. Publish the approved source as the stable GitHub Release `v1.7.0` with
   [Set as latest release](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)
   explicitly enabled. Check that `repos/mrtrollex/VaultBridge/releases/latest`
   returns `v1.7.0`. Selecting the highest semantic version would still pick v2.0.0.
2. Verify the [publication workflow](../.github/workflows/publish-ghcr.yml).
   It publishes `ghcr.io/mrtrollex/vaultbridge:1.7.0` and uses GitHub Latest
   to reconcile aliases. Require the exact tag, new `:1.7`, `:1` (from 1.6.0)
   and `:latest` (from 2.0.0) to resolve to the same verified v1.7.0 OCI index.
   Leave `:1.6` and `:1.6.0` unchanged. Freeze `:2` and `:2.0` at the
   [original `:2.0.0` digest](RELEASE_CHECKLIST.md#v200-published-image-verification)
   for recovery. Never point 2.x aliases at 1.x or delete the shared image.
3. After successful readback, prepend a withdrawal notice and link to v1.7.0 on
   [GitHub Release v2.0.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v2.0.0)
   (ID `479722251`). Keep it published as a historical stable release without Latest.
   Update recommended installs and links to v1.7.0. Preserve the original notes,
   assets, Git history, tags and immutable image digests, including release candidates.

Stop on any mismatch and record the actual pointers before recovery. No TrueNAS
catalog change is part of this plan.
