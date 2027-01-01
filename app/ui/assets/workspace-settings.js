import { el as element, setupNavigation } from "./navigation.js";
import { captureChoices, captureRestriction, settingsSerial, workspaceDiscovery, workspaceName } from "./quick-capture.js";

const get = id => document.getElementById(id);
const base = new URL("../../", location.origin + location.pathname);
const integration = window.location.pathname.endsWith("/integrations");
const upgrade = !integration && location.search === "?upgrade";
const accountChannel = "vaultbridge.admin-account.v1";
const restart = "Restart VaultBridge to apply changes.";
const savedWithoutDiscovery = "Settings saved. Could not check workspace access.";
const features = {
  automatic_indexing: "Automatic indexing",
  semantic_watch_enabled: "File watching",
  mcp_http_enabled: "MCP HTTP",
  mcp_write_enabled: "MCP writes",
  dashboard_quick_capture_enabled: "Quick Capture",
};
const capabilities = {
  read_note: "Read notes", list_notes: "List notes", literal_search: "Literal search",
  semantic_retrieval: "Semantic search", relationships: "Relationships", hygiene: "Knowledge Hygiene",
  knowledge_query: "Knowledge Query", duplicate_candidates: "Duplicate candidates", capture: "Capture",
  promotion: "Capture promotion", create_note: "Create notes", append_note: "Append to notes",
  update_note_section: "Update note sections",
};
const errors = {
  invalid_display_name: "Enter a display name of up to 128 UTF-8 bytes, or clear the field.",
  invalid_storage_binding: "Storage verification failed. Check the operator-confirmed directories and repository bindings.",
  mount_confirmation_required: "The preview changed. Reload the resolved configuration and confirm it again.",
  storage_identity_changed: "A directory no longer matches its saved storage identity.",
  exact_mcp_rules_required: "Enter exact Hosts and Origins to change these MCP HTTP rules.",
  workspace_binding_changed: "Detach the workspace and use a new identity for different storage.",
  default_identity_reserved: "The original default identity is reserved.",
  retired_workspace: "This workspace identity has been retired.",
  workspace_read_only: "The selected vault cannot grant write access.",
  previous_revision_contains_retired_workspace: "These settings include a retired workspace.",
  configuration_changed: "Settings changed elsewhere.",
  no_saved_revision: "There are no pending changes.",
  no_previous_revision: "There are no settings to restore.",
  permission_decision_history_full: "No more access decisions can be saved.",
  invalid_permission_decision: "Check the selected permissions.",
  invalid_mcp_rules: "Check the Hosts and Origins lists.",
  machine_key_source_already_set: "A machine key is already configured.",
  invalid_configuration: "Check workspace IDs and access. Denying read access requires writes and indexing to be off.",
  workspace_unavailable: "Verify the workspace directories and storage approval on the host.",
  invalid_password: "Enter the current administrator password.",
  scope_not_allowed: "Access denied for this workspace.",
  try_again: "Busy. Try again shortly.",
  invalid_credentials: "Check your administrator password.",
  state_unavailable: "Application state is unavailable. Check the state database and continuity file on the host.",
};
let csrf;
let snapshot;
let draft;
let discovery;
const workspaces = workspaceDiscovery(request, showDiscovery);
let changes;
let statusRequest;
let busy = false;
let refreshing = false;
let refreshRequested = false;
let generation = 0;
let deadline = 0;
let expiration;
let blocked = "";
let pendingCheck;
let keyDelivery = "";

get("heading").textContent = integration ? "Integrations" : "Settings";
const navigation = setupNavigation({current: get("heading").textContent});
document.title = `VaultBridge ${get("heading").textContent}`;

async function request(action, data, signal) {
  const post = data !== undefined;
  const response = await fetch("./api/" + action, {
    method: post ? "POST" : "GET", credentials: "same-origin", cache: "no-store", redirect: "error", signal,
    headers: {
      "X-VaultBridge-Account-Request": "1",
      ...(csrf ? {"X-VaultBridge-Account-CSRF": csrf} : {}),
      ...(post ? {"Content-Type": "application/json"} : {}),
    },
    ...(post ? {body: JSON.stringify(data)} : {}),
  });
  const result = await response.json().catch(() => null);
  if ((response.status === 401 && result?.detail !== "invalid_credentials") ||
      (response.status === 403 && result?.detail !== "scope_not_allowed")) throw Error("authentication_required");
  if (action === "index" && !signal.aborted) void refreshDiscovery(settingsSerial(response));
  if (!response.ok || !result) {
    const error = Error(errors[result?.detail] ?? "Could not confirm the request.");
    error.status = response.status;
    error.detail = result?.detail;
    throw error;
  }
  if (action === "spaces") return {...result, serial: settingsSerial(response)};
  return result;
}

async function configuration() {
  const state = await request("configuration?baseline=" + encodeURIComponent(get("baseline").value));
  if (!Number.isSafeInteger(state.serial) || !(state.active || state.saved || state.preview)) {
    throw Error("Could not verify the settings.");
  }
  return state;
}

function line(parent, title, value) {
  const row = element("p");
  row.append(element("strong", title + " "), element("span", value || "None"));
  parent.append(row);
}

function field(parent, title, control) {
  const label = element("label", title);
  if (control.type === "checkbox") label.prepend(control);
  else label.append(control);
  parent.append(label);
}

function checkbox(parent, title, checked, onChange) {
  const control = element("input");
  control.type = "checkbox";
  control.checked = checked;
  control.onchange = () => onChange(control.checked);
  field(parent, title, control);
  return control;
}

function selector(parent, title, values, value, onChange) {
  const select = element("select");
  for (const [id, label] of Object.entries(values)) {
    const option = element("option", label);
    option.value = id;
    select.append(option);
  }
  select.value = value;
  select.onchange = () => onChange(select.value);
  field(parent, title, select);
}

function renderWorkspaces() {
  const list = get("workspaces");
  const single = draft.spaces.length === 1;
  get("workspace-title").textContent = single ? "Workspace" : "Workspaces";
  list.replaceChildren();
  get("policies").replaceChildren();
  for (const space of draft.spaces) {
    const panel = element("fieldset");
    const id = space.space_id;
    const active = snapshot.active?.spaces.find(item => item.space_id === id);
    if (!single || (snapshot.active && !active)) panel.append(element("legend", active ? id : id + " · Pending"));
    const controls = element("div");
    controls.className = "workspace-fields";
    panel.append(controls);
    const name = element("input");
    name.maxLength = 128;
    name.value = space.label ?? "";
    name.oninput = () => {
      if (name.value) space.label = name.value;
      else delete space.label;
    };
    field(controls, "Display name", name);
    selector(controls, "Read", {allow: "Allowed", deny: "Denied"}, space.read, value => { space.read = value; });
    selector(controls, "Write", {allow: "Allowed", deny: "Denied"}, space.write, value => { space.write = value; });
    checkbox(controls, "Semantic index", space.indexing === "enabled", enabled => {
      space.indexing = enabled ? "enabled" : "disabled";
    });
    const policies = element("div");
    policies.append(element("h3", single ? "Paths and capabilities" : id + " · Paths and capabilities"));
    line(policies, "Vault", space.root);
    line(policies, "Semantic storage", space.semantic_data_path);
    line(policies, "Storage check", snapshot.validation[id] ?? errors[snapshot.validation.error] ?? "Awaiting validation");
    const checks = element("div");
    checks.className = "checks";
    for (const [id, title] of Object.entries(capabilities)) {
      checkbox(checks, title, space.capabilities.includes(id), enabled => {
        space.capabilities = enabled ? [...space.capabilities, id].sort() : space.capabilities.filter(value => value !== id);
      });
    }
    for (const [id, title] of Object.entries({obsidian_wikilink: "Obsidian links", markdown_link: "Markdown links"})) {
      checkbox(checks, title, space.dialects.includes(id), enabled => {
        space.dialects = enabled ? [...space.dialects, id].sort() : space.dialects.filter(value => value !== id);
      });
    }
    policies.append(checks);
    policies.append(element("p", "Activating a detachment retires this ID and removes its machine access. Markdown stays on disk."));
    const detach = element("button", "Detach from draft");
    detach.type = "button";
    detach.className = "link";
    detach.onclick = () => {
      if (!confirm("Detach this workspace and remove its machine access? Markdown will stay on disk.")) return;
      draft.spaces = draft.spaces.filter(item => item !== space);
      renderWorkspaces();
      renderChanges();
    };
    policies.append(detach);
    get("policies").append(policies);
    list.append(panel);
  }
  if (!draft.spaces.length) list.append(element("p", "No workspaces are attached."));
}

function showWorkspaceIds() {
  const {active, saved, preview} = snapshot;
  const spaces = [...(active?.spaces ?? []), ...(saved?.spaces ?? preview?.spaces ?? [])];
  return new Set(spaces.map(space => space.space_id)).size > 1;
}

function renderGrants() {
  const grants = get("grants");
  const identify = showWorkspaceIds();
  grants.replaceChildren();
  for (const grant of snapshot.expansion ?? []) {
    const prefix = identify ? grant.workspace + " / " : "";
    const label = prefix + grant.transport.toUpperCase() + " / " + grant.operation;
    const control = checkbox(grants, label, false, () => {
      get("verify-grants").hidden = !grants.querySelector(":checked");
      get("approval-password").value = "";
    });
    control.value = JSON.stringify(grant);
  }
  get("approval").hidden = !grants.childElementCount;
  get("verify-grants").hidden = true;
}

function guidedRevision(result) {
  const {active, saved, preview, mode, baseline_fixed, baseline} = result;
  const revision = preview ?? saved ?? active;
  return upgrade && mode === "upgrade" && baseline_fixed && baseline === "v1.6.0"
    && !(active && saved) && revision?.spaces.length === 1 && revision.spaces[0].space_id === "default"
    ? revision : null;
}

async function upgradeAccess(result, current) {
  const revision = guidedRevision(result);
  if (!revision || result.validation.default !== "available" || !live(current)) return;
  try {
    // Account recovery still serves configuration when the library failed to start.
    const {spaces} = await request("spaces", {});
    if (!live(current) || !Array.isArray(spaces)) return;
    const space = revision.spaces[0];
    if (space.read !== "allow") return "no-read";
    const effective = spaces.find(item => item.space_id === "default")?.read_capabilities;
    if (!Array.isArray(effective)) return;
    const allows = id => space.capabilities.includes(id) && effective.includes(id);
    if (!allows("read_note")) return "no-read";
    if (!allows("list_notes")) return "no-list";
    if (result.preview) return "preview";
    // Exercise the Dashboard operation itself. Semantic readiness can be false by policy.
    const listing = await request("list", {spaces: ["default"], limit: 1});
    if (listing.items.some(item => item.identity.space_id === "default")) return "note";
    if (listing.state === "complete") return "empty";
  } catch (error) {
    if (error.message === "authentication_required") throw error;
    // Keep the account and configuration accessible when the runtime is unavailable.
  }
}

function renderUpgrade(revision, access) {
  const {saved, preview, queued, error, validation} = snapshot;
  const space = revision.spaces[0];
  const available = validation.default === "available";
  const guidance = get("changes");
  get("change-bar").hidden = false;
  if (!available) {
    guidance.textContent = "Workspace unavailable. Stop and verify the original mounts and storage approval on the host.";
  } else if (!access) {
    guidance.textContent = "Cannot verify workspace access. Check VaultBridge startup and the index on the host, then reload. Your account remains accessible.";
  } else if (error) {
    guidance.textContent = "Activation failed. Check the original storage and saved configuration before retrying.";
  } else if (preview) {
    guidance.textContent = "Review the v1.6.0 paths and restrictions. Saving keeps your existing keys and permissions.";
  } else if (queued) {
    guidance.textContent = restart;
  } else if (saved) {
    guidance.textContent = "Import saved. The original settings are still in use.";
  } else {
    guidance.textContent = "Upgrade complete. Check your existing clients.";
  }

  const summary = get("upgrade-summary");
  summary.replaceChildren(element("h3", available ? "Storage verified" : "Storage unavailable"));
  line(summary, "Vault", space.root);
  line(summary, "Semantic index", `${space.semantic_data_path} · ${space.indexing}`);
  const policy = value => value === "allow" ? "allowed" : "denied";
  line(summary, "Workspace policy", `Read ${policy(space.read)} · Write ${policy(space.write)}`);
  line(summary, "Configured capabilities", space.capabilities.map(id => capabilities[id] ?? id).join(", "));
  line(summary, "Links", space.dialects.map(id => id === "obsidian_wikilink" ? "Obsidian" : "Markdown").join(", "));
  line(summary, "Features", Object.entries(features).map(([id, title]) =>
    `${title} ${revision.features[id] ? "on" : "off"}`).join(" · "));
  line(summary, "REST permissions", revision.permissions.rest.default?.map(id => capabilities[id] ?? id).join(", "));
  const wikilinks = revision.permissions.mcp_dialects.default?.includes("obsidian_wikilink");
  const tools = revision.permissions.mcp_tools.default?.filter(name =>
    wikilinks || (name !== "note_links" && name !== "note_backlinks"));
  line(summary, "MCP tools", tools?.join(", "));
  if (revision.features.mcp_http_enabled) {
    line(summary, "MCP hosts", revision.hosts.join(", "));
    line(summary, "MCP origins", revision.origins.join(", "));
  }
  get("import").hidden = !preview || !available;
  get("baseline-label").hidden = get("preview").hidden = true;
  get("settings").hidden = get("discard").hidden = true;
  get("activate").hidden = !saved || queued || !available;
  get("upgrade-check").textContent = {
    note: "In the Dashboard, select an existing note to verify its contents.",
    "no-read": "The imported policy keeps note reading disabled. Verify the paths and permissions above.",
    "no-list": "The imported policy keeps note listing disabled. Verify the paths and permissions above.",
    empty: "No notes were listed. Verify the vault path and original Markdown on the host.",
  }[access] ?? "";
  get("upgrade-next").hidden = !!preview || !available || !access || !!error;
}

async function refreshStatus() {
  const currentGeneration = generation;
  const current = discovery?.spaces.find(space => space.space_id === get("scope").value);
  const status = get("index-status"), diagnostics = get("service-status");
  const refreshButton = get("refresh");
  statusRequest?.abort();
  status.textContent = current ? "Checking index…" : "Choose a workspace to check its index.";
  diagnostics.replaceChildren();
  if (!current) {
    if (!discovery) status.textContent = "Workspace access unavailable. Wait, then refresh status.";
    else if (!discovery.spaces.length) status.textContent = "No readable workspace available. Check workspace access and startup.";
    refreshButton.disabled = !!discovery;
    return;
  }
  const {signal} = statusRequest = new AbortController();
  const spaces = discovery.spaces;
  line(diagnostics, spaces.length > 1 ? current.space_id : "Workspace", "Indexing " + current.indexing + " · " +
    current.read_capabilities.map(id => capabilities[id]).join(", "));
  refreshButton.disabled = true;
  const healthRequest = fetch(new URL("health", base), {
    credentials: "omit",
    cache: "no-store",
    redirect: "error",
    signal,
  })
    .then((response) => {
      if (!response.ok) throw Error();
      return response.json();
    })
    .then((health) => {
      if (signal.aborted || !live(currentGeneration)) return;
      if (typeof health.ok !== "boolean") throw Error();
      line(diagnostics, "Service", health.ok ? "Healthy" : "Check service status");
      // Only implicit default has rich health. Named health reports service status alone.
      if (spaces.length === 1 && current.space_id === "default" && typeof health.vault_exists === "boolean") {
        line(diagnostics, "Vault", health.vault_exists ? health.vault_notes + " notes" : "Unavailable");
        line(
          diagnostics,
          "Indexing",
          health.semantic_index_state +
            " · " +
            health.indexed_notes +
            " indexed notes · " +
            health.semantic_chunks +
            " chunks · " +
            (health.semantic_indexer_running ? "Indexer running" : "Indexer stopped") +
            (health.full_sync_required ? " · Full sync required" : "") +
            " · Last sync " +
            (health.last_successful_sync || "unavailable"),
        );
        return health;
      }
    })
    .catch(() => {
      if (!signal.aborted) diagnostics.append(element("p", "Health unavailable."));
    });
  const [health, result] = await Promise.all([
    healthRequest,
    request("index", {spaces: [current.space_id]}, signal).catch(error => {
      if (signal.aborted || !live(currentGeneration)) return;
      if (error.message === "authentication_required") return expire();
      status.textContent = error.message || "Search availability unknown";
    }),
  ]);
  if (!signal.aborted) refreshButton.disabled = false;
  if (signal.aborted || !live(currentGeneration) || result === undefined) return;
  status.replaceChildren();
  const unknown = () => line(status, "Semantic index", "Search availability unknown");
  const s = Array.isArray(result?.spaces) && result.spaces.length === 1 && result.spaces[0];
  if (
    s?.space_id !== current.space_id ||
    !["ready", "indexing", "disabled", "not_permitted", "unavailable"].includes(s.index_state) ||
    typeof s.search_available !== "boolean" ||
    typeof s.refresh_required !== "boolean"
  )
    return unknown();
  let { index_state: state, search_available: available, refresh_required: refreshRequired } = s;
  // The guarded observer also returns this row when it cannot inspect WAL safely.
  if (state === "unavailable" && !available && refreshRequired) {
    if (
      !health?.ok ||
      current.indexing !== "enabled" ||
      !current.read_capabilities.includes("semantic_retrieval") ||
      !["ready", "indexing", "uninitialized", "error"].includes(health.semantic_index_state) ||
      health.semantic_index_ready !== (health.semantic_index_state === "ready") ||
      typeof health.semantic_search_available !== "boolean" ||
      typeof health.semantic_indexer_running !== "boolean" ||
      typeof health.full_sync_required !== "boolean" ||
      (health.semantic_search_available && !health.vault_exists)
    )
      return unknown();
    state = health.semantic_index_state;
    available = health.semantic_search_available;
    refreshRequired = health.full_sync_required || health.semantic_indexer_running || state !== "ready" || !available;
  }
  line(
    status,
    "Semantic index · " + state,
    (available ? "Search available" : "Search unavailable") + (refreshRequired ? " · Refresh required" : ""),
  );
}

const toolCapabilities = {
  read_notes: "read_note", search_notes: "literal_search", related_notes: "semantic_retrieval",
  note_links: "relationships", note_backlinks: "relationships", knowledge_hygiene_scan: "hygiene",
  capture_note: "capture",
};
const writes = ["create_note", "append_note", "update_note_section", "capture"];

function hasKey(revision) {
  return revision.external_keys || revision.provisioned;
}

function canProvision() {
  const {mode, active, saved, preview} = snapshot;
  return mode === "fresh" && !preview && !(saved ?? active).external_keys && !active?.provisioned;
}

function needsKeyConfirmation() {
  return snapshot.saved?.provisioned && !snapshot.queued && canProvision() && keyDelivery !== "received";
}

function mcpState(revision) {
  if (!revision.features.mcp_http_enabled) return "Off in Settings";
  if (!hasKey(revision)) return "Needs a machine key";
  if (!revision.mcp_rules_approved) return "Needs exact Hosts and Origins";
  return revision.inherited_http ? "Configured with inherited rules" : "Configured";
}

// Intersect retained grants with the revision's policy. Live storage checks still apply.
function permissions(revision, space, transport) {
  const id = space.space_id;
  const mcp = transport === "mcp";
  const grants = revision.permissions;
  const operations = grants[mcp ? "mcp_tools" : "rest"];
  const dialects = grants[transport + "_dialects"];
  const names = Object.hasOwn(operations, id) ? operations[id] : [];
  const links = space.dialects.filter(d => Object.hasOwn(dialects, id) && dialects[id].includes(d));
  const supports = operation => space.capabilities.includes(operation) &&
    (!mcp || (Object.hasOwn(grants.mcp, id) && grants.mcp[id].includes(operation)));
  const allowed = names.filter(name => {
    const operation = mcp ? toolCapabilities[name] ?? name : name;
    if (space.read !== "allow" || !supports(operation)) return false;
    if (operation === "update_note_section" && !supports("read_note")) return false;
    if (operation === "semantic_retrieval" && space.indexing !== "enabled") return false;
    if (operation === "relationships" && !links.includes("obsidian_wikilink")) {
      // Direct links and backlinks use Obsidian. Markdown is available through scoped queries.
      return !mcp && links.includes("markdown_link") && names.includes("knowledge_query") && supports("knowledge_query");
    }
    return !writes.includes(operation) ||
      (space.write === "allow" && (!mcp || revision.features.mcp_write_enabled));
  });
  const enabled = hasKey(revision) && (!mcp || (revision.features.mcp_http_enabled && revision.mcp_rules_approved));
  const write = allowed.some(name => writes.includes(toolCapabilities[name] ?? name));
  const access = !enabled ? "off" : !allowed.length ? "no operations" : write ? "writes allowed" : "read only";
  return {access, names, links, effective: enabled ? allowed : []};
}

function showPermissions(summary, details, revision, title) {
  const identify = showWorkspaceIds();
  if (title) details.append(element("h3", title));
  if (!revision.spaces.length) line(summary, title, "No attached workspaces");
  for (const space of revision.spaces) {
    const rest = permissions(revision, space, "rest");
    const mcp = permissions(revision, space, "mcp");
    const name = identify ? space.space_id : "";
    const label = [title, name].filter(Boolean).join(" · ");
    const access = `REST ${rest.access} · MCP HTTP ${mcp.access}`;
    if (label) line(summary, label, access);
    else summary.append(element("p", access));
    if (name) details.append(element("h3", name));
    line(details, "REST", rest.effective.map(id => id === "relationships" && !rest.links.includes("obsidian_wikilink")
      ? "Relationships (Markdown via Knowledge Query)" : capabilities[id]).join(", "));
    line(details, "MCP tools", mcp.effective.join(", "));
    for (const [label, grant] of [["REST", rest], ["MCP", mcp]]) {
      const inactive = grant.names.filter(id => !grant.effective.includes(id));
      if (inactive.length) line(details, label + " grants not in use",
        inactive.map(name => label === "REST" ? capabilities[name] : name).join(", "));
      if (grant.links.length) line(details, label + " link grants",
        grant.links.map(id => id === "obsidian_wikilink" ? "Obsidian" : "Markdown").join(", "));
    }
  }
}

function renderPreview(revision) {
  const preview = get("preview");
  preview.replaceChildren();
  for (const space of revision.spaces) {
    const id = space.space_id;
    preview.append(element("h3", revision.spaces.length === 1 ? space.label || "Workspace" : [space.label, id].filter(Boolean).join(" · ")));
    line(preview, "Vault", space.root);
    line(preview, "Semantic storage", space.semantic_data_path);
    const validation = snapshot.validation;
    line(preview, "Storage check", Object.hasOwn(validation, id) ? validation[id] : errors[validation.error] ?? "Unavailable");
    const policy = value => value === "allow" ? "allowed" : "denied";
    line(preview, "Access", `Read ${policy(space.read)} · Write ${policy(space.write)} · Indexing ${space.indexing}`);
    line(preview, "Configured capabilities", space.capabilities.map(id => capabilities[id]).join(", "));
    line(preview, "Links", space.dialects.map(id => id === "obsidian_wikilink" ? "Obsidian" : "Markdown").join(", "));
  }
  line(preview, "Features", Object.entries(features).map(([id, title]) =>
    `${title} ${revision.features[id] ? "on" : "off"}`).join(" · "));
  line(preview, "Mount allowlist", revision.mounts.join(" · "));
  preview.append(element("h3", "Machine access after activation"));
  line(preview, "Keys", revision.external_keys ? "Operator-managed keys retained" : "No machine key");
  line(preview, "MCP HTTP", mcpState(revision));
  const details = element("details");
  details.append(element("summary", "Advanced · Rules and operation grants"));
  if (revision.features.mcp_http_enabled) {
    line(details, "Hosts", revision.hosts.join(", "));
    line(details, "Origins", revision.origins.join(", "));
  }
  showPermissions(preview, details, revision, "");
  preview.append(details);
  preview.append(element("p", "Host restrictions and read-only mounts still apply. Saving does not activate this configuration."));
}

function endpoint(id, name, path) {
  const url = element("code", new URL(path, base).href);
  const copy = element("button", "Copy URL");
  copy.type = "button";
  copy.className = "link";
  copy.setAttribute("aria-label", "Copy " + name + " URL");
  const feedback = element("span");
  feedback.setAttribute("role", "status");
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(url.textContent);
      feedback.textContent = "Copied";
    } catch {
      window.getSelection().selectAllChildren(url);
      feedback.textContent = "URL selected. Use your device’s Copy command.";
    }
  };
  get(id).replaceChildren(url, copy, feedback);
}

function showCapture() {
  const reason = discovery ? captureRestriction(captureChoices(discovery)) : "Workspace access unavailable.";
  navigation.show(!reason);
  if (!integration) return;
  const {saved} = snapshot;
  get("clip-state").textContent = reason || "Uses your Dashboard session.";
  if (saved && saved.features.dashboard_quick_capture_enabled !== discovery?.capture) {
    get("clip-state").textContent += saved.features.dashboard_quick_capture_enabled
      ? " Pending · Quick Capture on." : " Pending · Quick Capture off.";
  }
  get("open-capture").hidden = !!reason;
}

function renderConnections(revision) {
  const {active, saved, preview, mode, decisions} = snapshot;
  endpoint("rest-url", "REST", "api/v1");
  endpoint("mcp-url", "MCP", "mcp");
  endpoint("clip-url", "Dashboard", "ui/");
  const label = preview ? "Import preview" : saved ? "Pending" : "";
  const state = describe => {
    if (active && saved && describe(active) !== describe(saved)) {
      return `Now · ${describe(active)}. Pending · ${describe(saved)}.`;
    }
    return active ? describe(active) : label + " · " + describe(revision);
  };
  get("rest-state").textContent = state(r => hasKey(r) ? "Configured" : "Needs a machine key");
  get("mcp-state").textContent = state(mcpState);
  get("credential-source").textContent = revision.external_keys ? "Operator-managed keys. Keep using your existing keys."
    : active?.provisioned ? "Application-managed machine key · active."
    : needsKeyConfirmation() ? "The pending machine key cannot be shown again."
    : saved?.provisioned ? "Application-managed key saved. It works once the changes are applied on restart."
    : preview ? "No machine key. Save the import to manage access."
    : mode === "fresh" ? "No machine key yet. Generate one for REST or MCP HTTP." : "No machine key. Check the host configuration.";
  const eligible = canProvision();
  get("key-controls").hidden = !eligible;
  get("provisioning").querySelector("summary").textContent = !eligible ? "Machine key"
    : revision.provisioned ? "Replace pending key" : "Generate a machine key";
  get("provision").textContent = revision.provisioned ? "Replace key" : "Generate machine key";
  if (needsKeyConfirmation()) get("provisioning").open = true;
  get("key-guidance").textContent = revision.provisioned
    ? "Generating a new key replaces the saved key. Copy the replacement before leaving this page."
    : "Copy the key when it appears. Apply the changes on the next restart to use it.";
  const summary = get("permission-summary"), details = get("machine-permissions");
  summary.replaceChildren();
  details.replaceChildren();
  if (active && saved) showPermissions(summary, details, active, "Now");
  showPermissions(summary, details, revision, label);
  details.append(element("p", "Host restrictions and read-only mounts still apply."));
  get("decision").hidden = !!preview || mode === "fresh" || decisions.length > 0;
  if (preview) return;
  get("rules").textContent = revision.inherited_http
    ? "Inherited rules stay in place until edited or MCP HTTP is disabled. Changes require exact entries."
    : "Enter exact Hosts and Origins for the trusted client. Both lists are required to enable MCP HTTP.";
  get("hosts").value = revision.hosts.join("\n");
  get("origins").value = revision.origins.join("\n");
  renderGrants();
}

// A retained grant may become usable again without any change to the grant itself.
function restoredAccess(approved, proposed) {
  const restored = [];
  for (const space of proposed.spaces) {
    const before = approved.spaces.find(item => item.space_id === space.space_id);
    for (const [transport, operation, label] of [
      ["rest", "semantic_retrieval", "REST semantic search"], ["mcp", "related_notes", "MCP related_notes"],
    ]) {
      const allows = (revision, item) => permissions(revision, item, transport).effective.includes(operation);
      if (allows(proposed, space) && !(before && allows(approved, before))) {
        restored.push(`${space.space_id} · Restores ${label}`);
      }
    }
  }
  return restored;
}

function workspaceChanges(active, proposed) {
  const ids = revision => new Set(revision.spaces.map(space => space.space_id));
  const current = ids(active), next = ids(proposed);
  const removed = [...current].filter(id => !next.has(id));
  const added = [...next].filter(id => !current.has(id));
  const changes = [];
  if (removed.length) {
    const target = removed.length === 1 ? "this ID" : "these IDs";
    changes.push(`Remove ${removed.join(", ")}. Successful activation permanently retires ${target}.`);
  }
  if (added.length) changes.push(`Add ${added.join(", ")}.`);
  return changes;
}

function pendingChanges(active, saved) {
  const changes = [];
  for (const [id, title] of Object.entries(features)) {
    if (active.features[id] !== saved.features[id]) changes.push(title + (saved.features[id] ? " on" : " off"));
  }
  const groups = {spaces: "Workspace settings", hosts: "Hosts", origins: "Origins", permissions: "Machine access"};
  for (const [key, title] of Object.entries(groups)) {
    if (JSON.stringify(active[key]) !== JSON.stringify(saved[key])) changes.push(title);
  }
  if (saved.provisioned && !active.provisioned && !needsKeyConfirmation()) changes.push("Machine key");
  return changes.join(" · ");
}

function edited() {
  const original = snapshot.saved ?? snapshot.active;
  return draft && (JSON.stringify(draft.spaces) !== JSON.stringify(original.spaces) ||
    JSON.stringify(draft.features) !== JSON.stringify(original.features) ||
    (integration && ["hosts", "origins"].some(id => get(id).value !== original[id].join("\n"))));
}

function immediatePreferences() {
  const {active, saved, queued, error} = snapshot;
  // A failed discovery must never turn a preference edit into a pending configuration.
  if (integration || !active || saved || queued || error) return false;
  const runtime = revision => {
    const {dashboard_quick_capture_enabled, ...features} = revision.features;
    return JSON.stringify([features, revision.spaces.map(({label, ...space}) => space)]);
  };
  return runtime(draft) === runtime(active);
}

// Only extend changes already approved for restart. Keep access and storage decisions explicit.
function ordinarySave() {
  const {active, saved, queued, error} = snapshot;
  if (error || (saved && !queued) || integration || !discovery) return false;
  const original = saved ?? active;
  if (["mcp_http_enabled", "mcp_write_enabled"].some(id => !original.features[id] && draft.features[id])) return false;
  if (restoredAccess(original, draft).length) return false;
  return draft.spaces.length === original.spaces.length && draft.spaces.every((space, index) => {
    const before = original.spaces[index];
    return ["space_id", "root", "semantic_data_path", "read", "write", "capabilities", "dialects"]
      .every(key => JSON.stringify(space[key]) === JSON.stringify(before[key]));
  });
}

function renderChanges(failure = "", allowApply = !failure) {
  const {active, saved, queued, error, previous} = snapshot;
  const dirty = edited();
  const checkKey = needsKeyConfirmation();
  const message = get("changes");
  if (blocked) message.textContent = blocked;
  else if (failure) message.textContent = failure;
  else if (dirty && immediatePreferences()) message.textContent = "Changes apply immediately.";
  else if (dirty) message.textContent = ordinarySave() ? "Changes apply on the next restart."
    : "Save first, then confirm all pending changes for the next restart.";
  else if (error) message.textContent = "Changes could not be applied. " + (errors[error] ?? "Check the settings and storage on the host.");
  else if (saved && queued) message.textContent = restart;
  else if (saved) message.textContent = "Changes saved, but not scheduled.";
  else message.textContent = "";
  if (!blocked && !dirty && checkKey) {
    if (!integration) {
      const link = element("a", "Integrations");
      link.href = "./integrations";
      message.append(" Confirm or replace the pending key in ", link, ".");
    } else if (keyDelivery === "missing" && !failure) {
      message.textContent = "The machine key was not received. Replace it before scheduling changes.";
    } else {
      message.append(" Confirm you saved the machine key or replace it below.");
    }
  }
  if (!blocked && (dirty || (saved && !queued))) {
    const details = active ? workspaceChanges(active, draft) : [];
    const approved = queued ? saved : active;
    if (approved) details.push(...restoredAccess(approved, draft));
    if (active && !dirty) {
      const changes = pendingChanges(active, saved);
      if (changes) details.push(changes);
    }
    for (const detail of details) message.append(element("span", detail));
  }
  get("change-bar").hidden = !message.textContent;
  get("change-bar").classList.toggle("editing", !!dirty);
  get("change-bar").classList.toggle("failed", !!error || !!blocked || !!checkKey || !!failure);
  get("save").hidden = get("undo").hidden = !dirty || !!blocked;
  get("activate").hidden = !saved || queued || !!dirty || !!blocked || !!checkKey || !allowApply;
  get("key-saved").hidden = !integration || !checkKey || !!keyDelivery || !!dirty || !!blocked;
  get("activate").textContent = error ? "Retry on next restart" : "Apply on next restart";
  get("recheck").hidden = !blocked;
  get("recheck").textContent = pendingCheck ? "Check again" : "Load latest settings";
  get("discard").hidden = !saved || !!dirty || !!blocked;
  get("recover").hidden = !previous || !!dirty || !!blocked;
  const editors = ":is(#settings, #workspace-options, #integrations, #key-controls)";
  for (const control of document.querySelectorAll(editors + " :is(input, select, textarea, button)")) {
    control.disabled = !!pendingCheck;
  }
  get("import").inert = !!pendingCheck;
  for (const id of ["retain", "dismiss", "provision", "expand", "import-button"]) get(id).disabled = !!dirty || !!blocked;
}

function render(access, failure) {
  const {active, saved, preview, mode} = snapshot;
  draft = structuredClone(saved ?? active);
  const guided = guidedRevision(snapshot);
  const settings = !integration && !guided;
  showCapture();
  get("management").hidden = false;
  get("account-options").hidden = integration;
  get("import").hidden = !preview;
  get("import-title").hidden = !!guided;
  get("baseline").value = snapshot.baseline;
  get("baseline").disabled = snapshot.baseline_fixed;
  get("baseline-label").hidden = mode === "fresh";
  get("confirm-mounts").checked = false;
  get("settings").hidden = get("workspace-options").hidden = !settings || !draft;
  get("connections").hidden = !integration;
  get("integrations").hidden = !integration || !draft;
  get("advanced").hidden = !!guided || (integration && !draft);
  get("diagnostics").hidden = !settings;
  get("upgrade-summary").hidden = !guided;
  get("upgrade-next").hidden = true;
  get("preview").hidden = false;
  if (upgrade) get("heading").textContent = guided ? "Upgrade VaultBridge" : "Settings";
  if (integration) renderConnections(draft ?? preview);
  renderChanges(failure);
  if (guided) return renderUpgrade(guided, access);
  if (preview) return renderPreview(preview);
  if (integration) return;
  for (const select of document.querySelectorAll(".operator-mount")) {
    select.replaceChildren(element("option", ""));
    for (const path of snapshot.operator_mounts) select.append(element("option", path));
  }
  renderWorkspaces();
  get("features").replaceChildren();
  for (const [name, title] of Object.entries(features)) {
    checkbox(get("features"), title, draft.features[name], enabled => { draft.features[name] = enabled; });
  }
}

function clear() {
  generation++;
  navigation.hide();
  blocked = "";
  pendingCheck = undefined;
  keyDelivery = "";
  statusRequest?.abort();
  clearTimeout(expiration);
  deadline = 0;
  refreshRequested = false;
  csrf = snapshot = draft = discovery = undefined;
  workspaces.clear();
  get("management").hidden = true;
  if (upgrade) get("heading").textContent = "Settings";
  for (const id of ["preview", "upgrade-summary", "upgrade-check", "workspaces", "features", "machine-permissions", "grants",
    "policies", "administrator", "scope", "index-status", "service-status", "rules", "rest-state", "mcp-state",
    "clip-state", "rest-url", "mcp-url", "clip-url", "key-guidance", "changes", "credential-source",
    "permission-summary", "status"]) get(id).replaceChildren();
  get("advanced").open = get("provisioning").open = false;
  get("account-options").open = get("decision").open = false;
  get("provisioning").querySelector("summary").textContent = "Machine key";
  get("attach").reset();
  for (const select of document.querySelectorAll(".operator-mount")) select.replaceChildren();
  get("confirm-mounts").checked = false;
  get("hosts").value = get("origins").value = get("key").value = get("current").value = get("approval-password").value = "";
  get("key-result").hidden = true;
}

function expire() {
  clear();
  get("signin").href = upgrade ? "./?open=upgrade" : "./";
  get("signin").hidden = false;
  get("status").textContent = "Sign in as the administrator to manage VaultBridge.";
}

function live(current) {
  if (current !== generation || document.hidden) return false;
  if (Date.now() < deadline) return true;
  expire();
  return false;
}

// Refresh navigation independently of the editor. Another tab must not replace a draft or its serial.
function showDiscovery(available) {
  if (!live(generation)) return;
  const previous = discovery;
  discovery = available;
  const spaces = discovery?.spaces ?? [];
  get("status-choice").hidden = spaces.length < 2;
  if (discovery) {
    // A transient failure hides the selector without forgetting the user's last selection.
    const scope = get("scope");
    const selected = scope.options.length ? scope.value : location.hash.slice(1);
    scope.replaceChildren(new Option("Choose workspace", ""), ...spaces.map(s => new Option(workspaceName(s), s.space_id)));
    if (spaces.length === 1) scope.value = spaces[0].space_id;
    else if (spaces.some(s => s.space_id === selected)) scope.value = selected;
  }
  if (snapshot) {
    showCapture();
    if (!!previous !== !!discovery && edited()) renderChanges();
    if (discovery && get("status").textContent === savedWithoutDiscovery) get("status").textContent = "Settings saved.";
  }
  if (!refreshing && !integration && get("advanced").open && (!previous || !discovery)) void refreshStatus();
}

async function refreshDiscovery(target) {
  const current = generation;
  try {
    await workspaces.refresh(target);
  } catch {
    if (live(current)) expire();
  }
}

async function refresh() {
  if (document.hidden) return;
  if (busy || refreshing) {
    refreshRequested = true;
    return;
  }
  refreshing = true;
  const current = generation;
  const baseline = get("baseline").value;
  try {
    const started = Date.now();
    const session = await request("status");
    if (current !== generation) return;
    if (session.phase !== "account" || !Number.isFinite(session.expires_in)) return expire();
    deadline = started + session.expires_in * 1000;
    if (!live(current)) return;
    clearTimeout(expiration);
    expiration = setTimeout(expire, Math.min(deadline - Date.now(), 2147483647));
    csrf = session.csrf;
    const result = await configuration();
    if (!live(current)) return;
    const access = await upgradeAccess(result, current);
    if (!live(current)) return;
    get("administrator").textContent = "Signed in as " + session.username;
    if (!guidedRevision(result)) {
      // The editor must remain usable for recovery even if the library failed to start.
      await workspaces.refresh();
    }
    if (!live(current)) return;
    snapshot = result;
    blocked = "";
    pendingCheck = undefined;
    keyDelivery = "";
    get("status").textContent = "";
    get("signin").hidden = true;
    render(access);
    if (get("advanced").open && !integration) void refreshStatus();
  } catch (error) {
    if (current === generation) {
      if (error.message === "authentication_required") return expire();
      clear();
      get("signin").href = "./";
      get("signin").hidden = false;
      get("status").textContent = error.status ? error.message : "Could not load settings. Check the connection and reload.";
    }
  } finally {
    refreshing = false;
    if (refreshRequested) {
      refreshRequested = false;
      if (current !== generation || baseline !== get("baseline").value) void refresh();
    }
  }
}

async function showState(result, current, action, failure) {
  const access = await upgradeAccess(result, current);
  if (!live(current)) return;
  if (action === "preferences") changes.postMessage({preferences: result.serial});
  // A manual "Load latest settings" has no originating action or guaranteed notification.
  if (action === "preferences" || (!action && !guidedRevision(result))) {
    await workspaces.refresh(result.serial);
    if (!live(current)) return;
    if (action === "preferences") {
      get("status").textContent = discovery ? "Settings applied." : savedWithoutDiscovery;
    }
  }
  const key = result.machine_key;
  delete result.machine_key;
  keyDelivery = key ? "received" : action === "provision" ? "missing" : "";
  snapshot = result;
  blocked = "";
  render(access, failure);
  get("management").inert = false;
  if (key) {
    get("key").value = key;
    get("key-result").hidden = false;
    get("key").focus();
    get("key").select();
  } else get("change-bar").scrollIntoView({block: "nearest"});
}

function editableValues({spaces, features, hosts, origins, mounts}) {
  // The server orders workspaces by ID and serializes these two sets in sorted order.
  const fields = object => Object.keys(object).sort().map(key => [key, object[key]]);
  const workspaces = spaces.map(space => fields({
    ...space, capabilities: [...space.capabilities].sort(), dialects: [...space.dialects].sort(),
  }));
  return JSON.stringify([workspaces, fields(features), hosts, origins, mounts]);
}

function conflict(message = "Settings changed elsewhere. Copy any edits you want to keep before loading the latest settings.") {
  blocked = message;
  get("status").textContent = "";
  renderChanges();
}

function appliedPreferences(result) {
  // Keep the original snapshot and draft until the response can also rebuild the editor.
  if (!result.active || !Object.keys(snapshot).every(key => Object.hasOwn(result, key)) ||
      !Object.keys(snapshot.active).every(key => Object.hasOwn(result.active, key)) ||
      !Array.isArray(result.operator_mounts) || !result.validation || typeof result.validation !== "object" ||
      !Array.isArray(result.active.spaces) || !result.active.features) throw Error();
  // A preference save cannot change any grant within the running generation.
  if (result.active.number === snapshot.active.number &&
      JSON.stringify(result.active.permissions) !== JSON.stringify(snapshot.active.permissions)) throw Error();
  const values = editableValues(result.active);
  return result.saved === null && result.queued === false && result.error === null &&
    result.serial === snapshot.serial + 1 && result.active.number === snapshot.active.number &&
    values === editableValues(draft);
}

// A lost response may follow a committed write. Read back once, never replay the write.
async function recheck(current, operation) {
  let latest, preferencesApplied;
  try {
    latest = await configuration();
    if (operation?.action === "preferences") preferencesApplied = appliedPreferences(latest);
  } catch (error) {
    if (!live(current)) return;
    if (error.message === "authentication_required") return expire();
    pendingCheck = operation ?? {};
    blocked = "Could not verify the changes. Editing is paused until you check again.";
    renderChanges();
    return;
  }
  if (!live(current)) return;
  pendingCheck = undefined;
  const {action, number, error} = operation ?? {};
  const rejected = error?.status === 409;
  const changed = error?.detail === "configuration_changed";
  const clientError = error?.status >= 400 && error.status < 500;
  const unchanged = latest.serial === snapshot.serial && latest.saved?.number === number &&
    latest.queued === snapshot.queued;
  if (action === "provision") {
    if (changed) {
      return conflict("Settings changed elsewhere. Your key request was rejected. Load and review the latest settings.");
    }
    if (unchanged) {
      // A failed replacement leaves the original key in place. Never confirm it automatically.
      blocked = "";
      get("status").textContent = clientError ? error.message : "Could not generate a new machine key.";
      return renderChanges(latest.queued ? "Your earlier changes are still scheduled." : "");
    }
    if (latest.queued || clientError) {
      return conflict("Could not confirm the key request. Load and review the latest settings.");
    }
  }
  if (action === "import") {
    if (changed || error.detail === "already_imported") {
      return conflict("Settings changed elsewhere. Your import was not saved. Load and review the latest settings.");
    }
    // A saved configuration does not identify which tab imported it.
    if (error.status >= 400 && latest.preview && latest.serial === snapshot.serial &&
        latest.preview_token === snapshot.preview_token) {
      blocked = "";
      get("confirm-mounts").checked = false;
      get("status").textContent = "No settings have been saved or scheduled.";
      return renderChanges("Could not save the import. Review the paths and confirm the mount allowlist before trying again.");
    }
    return conflict("Could not confirm the import. Load and review the latest settings before continuing.");
  }
  if (action === "recover_configuration" || action === "permissions") {
    const recovery = action === "recover_configuration";
    if (changed) {
      const reason = recovery ? "Settings were not restored." : "Your access decision was not saved.";
      return conflict(`Settings changed elsewhere. ${reason} Load the latest settings before trying again.`);
    }
    if (!unchanged) {
      // The public state cannot identify who restored settings or made an access decision.
      const what = recovery ? "the restore request" : "the access decision";
      return conflict(`Could not confirm ${what}. Load the latest settings and check them before trying again.`);
    }
    const failure = recovery ? "Could not restore settings." : "Could not save the access decision.";
    const queue = latest.queued ? " Your earlier changes are still scheduled." : "";
    blocked = "";
    if (error.detail === "permission_decision_history_full") return renderChanges(error.message + queue, true);
    return renderChanges(failure + queue + " Try again in Advanced.");
  }
  if (action === "activate" && (rejected || latest.saved?.number !== number)) return conflict();
  if (action === "discard" && (latest.active?.number !== snapshot.active?.number ||
      (latest.saved && latest.saved.number !== number))) return conflict();
  if (action === "save" || action === "preferences") {
    if (action === "preferences" && (rejected || !unchanged)) {
      if (rejected || !preferencesApplied) return conflict();
      return showState(latest, current, action);
    }
    if (latest.serial === snapshot.serial) {
      blocked = "";
      get("status").textContent = "Changes were not saved. Your edits are still here.";
      renderChanges();
      return;
    }
    // A matching readback can recover a save, but can never authorize activation.
    const edits = saveData();
    edits.spaces = [...edits.spaces].sort((a, b) => a.space_id < b.space_id ? -1 : a.space_id > b.space_id ? 1 : 0);
    if (rejected || latest.queued || latest.serial !== snapshot.serial + 1 ||
        latest.saved?.number !== latest.serial || editableValues(latest.saved) !== editableValues(edits)) return conflict();
  }
  let failure = "";
  if (action === "discard" && latest.saved) {
    const state = latest.queued ? "They are still scheduled." : "They are still pending.";
    failure = `Could not discard changes. ${state} Try again in Advanced.`;
  }
  await showState(latest, current, action, failure);
  if (!live(current)) return;
  if (!snapshot.queued && clientError) {
    get("status").textContent = error.message;
  } else if (action === "provision" && !needsKeyConfirmation()) {
    get("status").textContent = "The machine key was not received. Check the key settings before trying again.";
  }
}

async function mutate(action, data = {}) {
  if (busy || refreshing || !snapshot || !live(generation) || (blocked && action !== "recheck")) return;
  if (action === "activate" && needsKeyConfirmation()) return;
  const current = generation;
  const schedule = action === "save" && ordinarySave();
  const replacing = action === "provision" && snapshot.saved?.provisioned;
  let number = snapshot.saved?.number;
  busy = true;
  get("management").inert = true;
  if (replacing && keyDelivery === "received") keyDelivery = "";
  get("key").value = "";
  get("key-result").hidden = true;
  get("status").textContent = "Checking settings…";
  try {
    if (action === "recheck") {
      get("status").textContent = "";
      return await recheck(current, pendingCheck);
    }
    if (action === "preferences" && !discovery) {
      await workspaces.refresh();
      if (!live(current)) return;
      if (!discovery) {
        get("status").textContent = "Could not check workspace access. Your edits are still here. Try again.";
        return;
      }
    }
    if (action === "activate") {
      const latest = await configuration();
      if (!live(current)) return;
      if (latest.serial !== snapshot.serial || latest.saved?.number !== number || latest.queued) return conflict();
    }
    let result = await request(action, {...data, serial: snapshot.serial});
    if (!live(current)) return;
    if (action === "preferences" && !appliedPreferences(result)) throw Error();
    if (schedule) {
      if (!result.saved || result.queued || result.error || !Number.isSafeInteger(result.serial) ||
          result.serial <= snapshot.serial) throw Error();
      number = result.saved.number;
      action = "activate";
      result = await request("activate", {serial: result.serial});
      if (!live(current)) return;
    }
    if (action === "activate" && (!result.queued || result.saved?.number !== number)) throw Error();
    get("status").textContent = "";
    await showState(result, current, action);
  } catch (error) {
    if (live(current)) {
      if (error.message === "authentication_required") return expire();
      get("status").textContent = "";
      if (action === "activate" || replacing || !(error.status >= 400 && error.status < 500) || error.status === 409) {
        await recheck(current, {action, number, error});
        if (!live(current)) return;
      } else get("status").textContent = error.message;
      get(get("status").textContent ? "status" : "change-bar").scrollIntoView({block: "center"});
    }
  } finally {
    busy = false;
    get("management").inert = false;
    get("current").value = get("approval-password").value = "";
    if (refreshRequested) {
      refreshRequested = false;
      void refresh();
    }
  }
}

function lines(id) {
  if (!integration || get(id).value === draft[id].join("\n")) return draft[id];
  return get(id).value.split("\n").map(line => line.trim()).filter(Boolean);
}

function saveData() {
  const {spaces, features} = draft;
  const mounts = [...new Set(spaces.flatMap(space => [space.root, space.semantic_data_path]))].sort();
  return {spaces, features, hosts: lines("hosts"), origins: lines("origins"), mounts};
}

get("advanced").ontoggle = () => {
  if (!integration && get("advanced").open && snapshot) void refreshStatus();
};
get("scope").onchange = refreshStatus;
get("refresh").onclick = () => {
  if (discovery) return refreshStatus();
  get("refresh").disabled = true;
  return refreshDiscovery();
};
get("baseline").onchange = () => void refresh();
get("import-button").onclick = () => {
  if (!get("confirm-mounts").checked) {
    get("status").textContent = "Confirm the mount allowlist before importing.";
    get("status").scrollIntoView({block: "center"});
    return;
  }
  void mutate("import", {
    baseline: get("baseline").value, mounts: snapshot.preview.mounts, preview_token: snapshot.preview_token,
  });
};
get("attach").onsubmit = event => {
  event.preventDefault();
  const space = Object.fromEntries(new FormData(event.currentTarget));
  if (!space.label) delete space.label;
  draft.spaces.push({
    ...space, read: "allow", write: "deny", indexing: "enabled",
    dialects: ["obsidian_wikilink", "markdown_link"], capabilities: Object.keys(capabilities),
  });
  event.currentTarget.reset();
  renderWorkspaces();
  renderChanges();
};
for (const id of ["workspaces", "features", "policies", "hosts", "origins"]) {
  get(id).oninput = get(id).onchange = () => {
    get("status").textContent = "";
    renderChanges();
  };
}
get("save").onclick = () => {
  if (!edited()) return;
  if (immediatePreferences()) {
    const labels = Object.fromEntries(draft.spaces.map(space => [space.space_id, space.label ?? null]));
    void mutate("preferences", {labels, capture: draft.features.dashboard_quick_capture_enabled});
  } else void mutate("save", saveData());
};
get("undo").onclick = () => {
  get("status").textContent = get("current").value = get("approval-password").value = "";
  render();
};
get("activate").onclick = () => void mutate("activate");
get("key-saved").onclick = () => {
  keyDelivery = "received";
  renderChanges();
};
get("recheck").onclick = () => void mutate("recheck");
get("discard").onclick = () => {
  if (confirm("Discard all pending changes?")) void mutate("discard");
};
get("recover").onclick = () => {
  if (confirm("Load recovery settings and replace any pending changes? You can check them before applying.")) {
    void mutate("recover_configuration");
  }
};
get("provision").onclick = () => void mutate("provision", {current: get("current").value});
for (const decision of ["retain", "dismiss", "expand"]) {
  get(decision).onclick = () => void mutate("permissions", {
    decision, current: decision === "expand" ? get("approval-password").value : "",
    grants: decision === "expand" ? [...get("grants").querySelectorAll(":checked")].map(input => JSON.parse(input.value)) : [],
  });
}

if (window.isSecureContext && window.top === window.self && navigator.locks?.request && "BroadcastChannel" in window) {
  changes = new BroadcastChannel(accountChannel);
  get("logout").onclick = async () => {
    const current = generation;
    await navigator.locks.request(accountChannel, async () => {
      if (!live(current) || busy) return;
      get("management").inert = true;
      changes.postMessage("changing");
      try {
        if ((await request("logout", {})).ok !== true) throw Error();
        clear();
        location.replace("./");
      } catch {
        expire();
        get("status").textContent = "Could not confirm sign-out. Check your account.";
      } finally {
        get("management").inert = false;
        changes.postMessage("settled");
      }
    });
  };
  changes.addEventListener("message", async event => {
    if (event.data === "changing") clear();
    if (event.data === "settled") void refresh();
    if (!Number.isSafeInteger(event.data?.preferences)) return;
    if (refreshing && !snapshot) {
      // Supersede both initial reads. Refresh queues a fresh load when the old request settles.
      clear();
      return refresh();
    }
    if (snapshot && !guidedRevision(snapshot)) await refreshDiscovery(event.data.preferences);
  });
  window.addEventListener("pagehide", clear);
  window.addEventListener("pageshow", () => void refresh());
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) clear();
    else void refresh();
  });
} else {
  get("status").textContent = "Use VaultBridge's configured HTTPS address in a supported browser.";
}
