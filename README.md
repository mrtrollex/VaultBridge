<p align="center">
  <img src="docs/assets/vaultbridge-logo.webp" alt="VaultBridge" width="180">
</p>

# VaultBridge

**VaultBridge is a self-hosted knowledge layer that connects your Markdown notes to AI.**
Capture a decision in your Obsidian vault, ask why you made it months later and check
the answer against the original note. You control access by workspace and operation.
Your files stay usable in Obsidian or any text editor.

[VaultBridge v1.7.1](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.7.1) · [Release evidence](docs/RELEASE_CHECKLIST.md#v171-publication) ·
[MIT](LICENSE) · Python 3.12 · Linux/amd64 container · [Quick start](#quick-start)

**Upgrading from v1.6.0?** Keep your current image pinned until you can complete
a [supervised migration](docs/VB161F_DEPLOYMENT.md#before-changing-an-installation).
In a Docker test with the TrueNAS Community settings, switching only the image
to v1.7.0 left the service running but unable to read notes.

## Check an answer against your notes

> Where did we decide to hold the amber lantern workshop, why, and which note says so?

**The courtyard, because it has step-free access.** Open [`Decisions/Lantern.md`](docs/PRODUCT_ADOPTION.md#decision-note)
to compare the answer with the single synthetic note.

In [one read-only walkthrough](docs/PRODUCT_ADOPTION.md#ai-integration-results), Codex CLI
0.177.3 on Windows searched for “amber lantern” and read the full note through the
Model Context Protocol (MCP). It returned the decision, reason and exact path.
Other clients and models were not verified in this walkthrough.

<a id="what-you-can-do-in-v20"></a>

## What you can do

- **Capture ideas with Web Clipper.** Copy a page’s title and URL, optionally including selected text, then review the clip in Quick Capture before saving.
  You can also create a Markdown note through an authorized client.
- **Recover context.** Search by phrase or meaning in the web library. Narrow results
  by tag or folder with Knowledge Query and open the matching notes.
- **Trace a decision.** Follow outgoing links and verified backlinks through MCP or REST
  to find the plans that refer to a note.
- **Keep notes current.** With write permission, append an update or use MCP to
  [edit one section](docs/MCP.md#edit-a-note-section).
  Section edits check for stale revisions and refuse ambiguous headings.
- **Review vault hygiene.** Inspect ambiguous links and possible duplicates through MCP
  or REST. You decide what to fix. These checks leave the files unchanged.
- **Control access.** Manage up to eight [Knowledge Spaces](docs/KNOWLEDGE_SPACES.md)
  from one local administrator account. The SQLite search index can be rebuilt from Markdown.

## Quick start

The walkthrough assumes you manage a Linux/amd64 host with Docker Compose, DNS,
a dedicated trusted HTTPS reverse proxy and persistent local storage with SQLite locking.
Keep the backend private. The embedding model runs on your CPU and needs an initial
download unless cached.

**Before connecting AI**, consider what you share. VaultBridge retrieves the notes.
Your AI client produces the answer. A hosted provider may receive your question,
note paths, excerpts and entire notes returned to the client.

1. Follow the [deployment guide](docs/VB161F_DEPLOYMENT.md) with a disposable
   read-only vault. In step 1, use the [v1.7.1 files](https://github.com/mrtrollex/VaultBridge/tree/v1.7.1)
   and `ghcr.io/mrtrollex/vaultbridge:1.7.1` or its [index digest](docs/RELEASE_CHECKLIST.md#v171-publication)
   in place of the v1.7.0 examples. Search for “amber lantern workshop” and open the result.
   You can stop here without an AI client.
2. [Try the question with Codex CLI](docs/MCP.md#verify-a-decision-with-codex-cli).
   Verify read-only tools over authenticated Streamable HTTP before asking.

**Upgrading?** Review [backup and migration requirements](docs/VB161F_DEPLOYMENT.md#before-changing-an-installation).
**Using TrueNAS?** Check the [separate requirements](README_TRUENAS.md).
The published image alone does not establish catalog compatibility or a verified upgrade.

## Setup and integration guides

| I want to… | Start here |
| --- | --- |
| Install or upgrade with Docker | [Compose and storage](docs/VB161F_DEPLOYMENT.md#compose-and-storage) |
| Try read-only local MCP on Windows x64 | [Windows Quick Setup (source candidate)](docs/WINDOWS.md) |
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
Named-workspace artifacts in format version 2 cannot be handed directly to v1.4.0 for an in-place downgrade.
See [security reporting](SECURITY.md), [architecture contracts](ARCHITECTURE.md) and
[v1.7.0 release notes and recovery limits](docs/V170_RELEASE_NOTES.md).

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

The [v1.0 story](https://richardsenko.com/vaultbridge-1-0/) is historical.
The [quick start](#quick-start) uses the published v1.7.1 image.
VaultBridge is licensed under the [MIT License](LICENSE).
