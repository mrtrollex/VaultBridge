<p align="center">
  <img src="docs/assets/vaultbridge-logo.webp" alt="VaultBridge" width="180">
</p>

# VaultBridge

**A self-hosted REST, MCP and semantic-search bridge for Markdown vaults.**
Use it to connect Obsidian notes to AI clients, scripts and automations while keeping your files
portable. Markdown remains the source of truth; local CPU embeddings and a rebuildable SQLite
index provide semantic retrieval. Your vault stays usable without VaultBridge.

[Release v1.6.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.6.0) ·
[MIT](LICENSE) · Python 3.12 · Linux/amd64 container

- Read, list, search, create and append notes through a small authenticated API.
- Find related notes and verified relationships; use bounded Knowledge Query and read-only Hygiene.
- Capture Markdown and explicitly review/promote it through the CLI.
- Start with one vault and the administrator library; opt into isolated Knowledge Spaces when needed.
- Keep embeddings local, note paths vault-relative and indexes disposable.

## Quick start

For the [unpublished v2.0.0 source](docs/V200_RELEASE_NOTES.md), follow [deployment and migration](docs/VB161F_DEPLOYMENT.md).
Prepare verified storage, persistent application state, continuity and a dedicated HTTPS proxy
before starting Compose. Claim the administrator at `/ui/account/`, review Settings, activate
and restart. Use `/ui/` for the library and Quick Capture. Machine clients retain separate credentials.

For an existing release use the instructions from its exact tag, for example
[v1.6.0](https://github.com/mrtrollex/VaultBridge/tree/v1.6.0).

## Setup and integration guides

| I want to… | Start here |
| --- | --- |
| Install with Docker | [Docker setup and operations](docs/DOCKER.md) |
| Install the TrueNAS Community App | [TrueNAS runbook](README_TRUENAS.md) |
| Configure named roots, policies and scopes | [Knowledge Spaces](docs/KNOWLEDGE_SPACES.md) |
| Use REST, health or semantic retrieval | [REST API guide](docs/API.md) |
| Connect an MCP client (stdio or HTTP) | [MCP integration](docs/MCP.md) |
| Use Query, Capture, Promotion or index maintenance | [CLI guide](docs/CLI.md) |
| Understand administrator sessions and privacy | [Administrator application](docs/DASHBOARD.md) |
| Develop or contribute | [Contributing](CONTRIBUTING.md), [development setup](DEVELOPMENT.md) |

## Security and operational limits

Use HTTPS through a trusted reverse proxy or a private VPN for remote access. Do not expose plain
HTTP publicly. VaultBridge provides note operations, not arbitrary filesystem access or a delete API.
Fresh writable installations default to MCP writes. Review grants and exact HTTP Host and Origin
rules before activation. Upgrades retain prior limits. Local stdio trusts the launching OS account.
The default note-size limit is 1,000,000 bytes; oversized files can cause partial retrieval coverage.
See [local administrator setup and recovery](docs/VB161C_ACCOUNT.md) for the HTTPS account wizard.
See [managed workspaces and features](docs/VB161D_MANAGED_SETTINGS.md) for Settings, Integrations and activation.

Keep a single semantic writer per data layout. Stop serving/stdio before CLI writes or index maintenance
on the same writable state. Preserve uncertain-write requests/artifacts and reconcile before retry.
Named/v2 artifacts cannot be handed directly to v1.4.0 for an in-place downgrade.
See [security reporting](SECURITY.md), [architecture contracts](ARCHITECTURE.md) and
[release notes and recovery limits](docs/V200_RELEASE_NOTES.md).

## Project navigation

- [Product roadmap](ROADMAP.md) — candidate priorities, themes and non-goals
- [Backlog](BACKLOG.md#current-work-entry-point) — task contracts and current-work navigation
- [Current state](PROJECT_STATE.md) — compact factual snapshot and open operational gates
- [Changelog](CHANGELOG.md) and [release ledger](docs/RELEASE_CHECKLIST.md) — changes and evidence
- [Architecture](ARCHITECTURE.md) and [ADRs](docs/adr/) — current ownership and decisions
- [Codex Playbook](docs/CODEX_PLAYBOOK.md) — task, checks and fresh-review workflow
- [Documentation index](docs/README.md) and [history](docs/history/README.md)

<p align="center">
  <img src="docs/assets/vaultbridge-architecture.webp" alt="Clients connect through VaultBridge to portable Markdown and a local semantic index" width="720">
</p>

Read the [story behind v1.0](https://richardsenko.com/vaultbridge-1-0/).
VaultBridge is licensed under the [MIT License](LICENSE).
