# VaultBridge v1.6.0 release preparation

> Historical preparation record. For current setup see [v2.0.0](V200_RELEASE_NOTES.md).

The candidate adds a Dashboard for opt-in named Knowledge Spaces. It delivers readable-space
selection and index status, scoped Browse, a raw Markdown reader, federated Search with coverage,
and optional Quick Capture. Knowledge Query and Relationships remain available through their
existing interfaces. Their named Dashboard views are deferred under VB-156D.

Single-vault deployments can upgrade with their existing configuration. Public REST, MCP and CLI
contracts and the legacy Dashboard remain compatible. Markdown remains authoritative and each
semantic index remains derived and rebuildable.

## Upgrade an existing TrueNAS installation

1. Record the running image digest or exact source revision and save the app configuration, including
   dataset mappings, UID/GID, proxy settings and secrets. Back up or snapshot the Markdown datasets.
   Keep the prior app definition and image available for rollback.
2. After publication and image verification, use the verified v1.6.0 digest for an image-based Custom
   App. For a source-built Custom App, follow the
   [TrueNAS update procedure](../README_TRUENAS.md#updating-the-truenas-managed-app) to verify the
   `v1.6.0` tag against the full release commit SHA and check out that commit before building.
   For a no-Git installation, follow the [verified bundle procedure](../README_TRUENAS.md#bundle-and-no-git-updates)
   using the same full commit SHA.
   Stop the previous instance before starting another instance against the same writable datasets.
   Preserve the mounts and environment to retain the current composition.
3. Check `/health/live`, the mode-appropriate health/readiness endpoints, and an authenticated
   list/read against a known note. Check index readiness separately when indexing is enabled.
   Verify Dashboard unlock, expected view availability and logout from the canonical URL.

### Opt in to named Knowledge Spaces and Quick Capture

For an existing legacy deployment, verify the v1.6.0 upgrade first with the existing mode. Then
use a Custom App definition that can explicitly set environment variables and dataset mounts.
For catalog-managed installations, use catalog-supported updates for legacy operation or plan a
separate move to a Custom App. The catalog form has its own delivery lifecycle.

- Use the current vault and data mounts as the named `default`. For example, with `/vault` and
  `/data` as the existing paths, keep both environment settings and set the `default` record's
  `root` and `semantic_data_path` to those exact paths. Mount any additional space on independently
  disjoint container paths such as `/research` and `/research-data`. Grant the app UID/GID only
  the required dataset access.
- Inject `KNOWLEDGE_SPACES_JSON` directly into the app environment using the
  [configuration schema and example](KNOWLEDGE_SPACES.md#configuration-and-composition). Retain
  `indexing: "enabled"` and the `semantic_retrieval` capability where semantic search is needed.
  Leave the generic Compose defaults in place for single-vault operation.
- Use a dedicated hostname with one canonical HTTPS issuer. Inventory every listener and proxy
  path on that hostname. For TLS termination in front of the bundled Uvicorn server, preserve the
  public `Host`, replace incoming `X-Forwarded-Proto` with `https` on the HTTPS route, and limit
  `FORWARDED_ALLOW_IPS` to the trusted proxy peer addresses. Restrict direct access to the app
  listener and redact sensitive query parameters in proxy logs. Drain old Dashboard pages and
  in-flight session responses before changing composition. See [Dashboard proxy requirements](https://github.com/mrtrollex/VaultBridge/blob/v1.6.0/docs/DASHBOARD.md#dedicated-hostname-and-proxy-trust).
- For each intended capture destination, set `read: "allow"`, `write: "allow"` and include
  `capture` in its capabilities. Give the app filesystem write access to that vault. Set
  `DASHBOARD_QUICK_CAPTURE_ENABLED=true` in the same Custom App definition. After restart, use the
  current API key and select **Enable Quick Capture for 24 hours** at unlock. Choose the destination
  explicitly, save a disposable test capture, and verify `Inbox/Captures/<capture_id>.md` in the
  intended vault. Access after the 24-hour grant expires is read-only for the rest of the session.

## Rollback

Stop the candidate and preserve current Markdown, including captures created after the upgrade.
Reapply the previous verified image or source, app settings, mounts and proxy configuration.
For legacy rollback, restore the previous `VAULT_PATH` and `SEMANTIC_DATA_PATH` and remove
`KNOWLEDGE_SPACES_JSON` and the browser capture flag from the app environment. Drain old session
responses, clear site data for the retired origin if needed, and unlock again on the restored
origin. Copy or relocate any required notes from additional roots deliberately. Leave derived
indexes with their matching deployment or rebuild them offline if required. Repeat health,
authenticated read, Dashboard and readiness checks after restart.

## Release gates

| Gate | Required evidence |
| --- | --- |
| Source readiness | [VB-156E qualification](VB156E_QUALIFICATION.md), successful managed validation and separate independent review on the candidate. Before release, require complete CI on the exact release commit and explicit owner acceptance of any carried profile limits. |
| Image publication | Authorized tag and release, successful GHCR publication, matching revision/version labels and verified anonymous pull by digest. Run the synthetic legacy and named smoke checks with that digest. |
| Deployment verification | Operator verification on the installed digest, trusted proxy/hostname inventory, practical Dashboard and capture testing, and documented rollback. |
| TrueNAS catalog delivery | Separate upstream package/form review and installed lifecycle verification. |

v1.5.0 remains the published baseline during this preparation.
