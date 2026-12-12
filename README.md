<p align="center">
  <img src="docs/assets/vaultbridge-logo.webp" alt="VaultBridge" width="180">
</p>

# VaultBridge

**A self-hosted REST, MCP and semantic-search bridge for Markdown vaults.**
Use it to connect Obsidian notes to AI clients, scripts and automations while keeping your files
portable. Markdown remains the source of truth; local CPU embeddings and a rebuildable SQLite
index provide semantic retrieval. Your vault stays usable without VaultBridge.

[Stable v2.0.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v2.0.0) ·
[MIT](LICENSE) · Python 3.12 · Linux/amd64 container

- Read, list, search, create and append notes through a small authenticated API.
- Find related notes and verified relationships; use bounded Knowledge Query and read-only Hygiene.
- Browse, read, search and run Knowledge Query in the Deep Ocean web library.
- Review Web Clipper text in Quick Capture, save to a permitted workspace and promote via CLI.
- Use MCP for batch reads and, when authorized, capture and guarded section edits.
- Manage one default vault or up to eight Knowledge Spaces from one local administrator account.
- Keep embeddings local, note paths vault-relative and indexes disposable.

## Quick start

1. Start with the [v2.0.0 installation and migration guide](docs/VB161F_DEPLOYMENT.md).
   Use `ghcr.io/mrtrollex/vaultbridge:2.0.0` or build the tagged source. Before upgrading,
   review [backup, recovery and qualification limits](docs/V200_RELEASE_NOTES.md).
2. Configure a dedicated HTTPS proxy, verify storage and persist state and continuity separately.
   Initialize the account store as directed for a fresh install or upgrade.
3. Claim the administrator at `/ui/account/`, review Settings and machine grants, activate and
   restart. Open `/ui/` for the library or `/ui/#quick-capture` for capture.

## Setup and integration guides

| I want to… | Start here |
| --- | --- |
| Install or upgrade with Docker | [Compose and storage](docs/VB161F_DEPLOYMENT.md#compose-and-storage) |
| Check TrueNAS compatibility and catalog limits | [TrueNAS runbook](README_TRUENAS.md) |
| Configure named roots, policies and scopes | [Knowledge Spaces](docs/KNOWLEDGE_SPACES.md) |
| Use REST, health or semantic retrieval | [REST API guide](docs/API.md) |
| Connect an MCP client (stdio or HTTP) | [MCP integration](docs/MCP.md) |
| Use Query, Capture, Promotion or index maintenance | [CLI guide](docs/CLI.md) |
| Understand administrator sessions and privacy | [Administrator application](docs/DASHBOARD.md) |
| Develop or contribute | [Contributing](CONTRIBUTING.md), [development setup](DEVELOPMENT.md) |

## Security and operational limits

Use a dedicated HTTPS origin for administrator access, including over a VPN. Do not expose plain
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
