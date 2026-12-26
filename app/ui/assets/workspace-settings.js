import "./theme.js";

﻿const get = id => document.getElementById(id);
const integration = window.location.pathname.endsWith("/integrations");
const upgrade = !integration && location.search === "?upgrade";
const accountChannel = "vaultbridge.admin-account.v1";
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
  invalid_storage_binding: "Storage verification failed. Check the operator-confirmed directories and repository bindings.",
  mount_confirmation_required: "The preview changed. Reload the resolved configuration and confirm it again.",
  storage_identity_changed: "A directory no longer matches its saved storage identity.",
  exact_mcp_rules_required: "Enter exact Hosts and Origins to change these MCP HTTP rules.",
  workspace_binding_changed: "Detach the workspace and use a new identity for different storage.",
  default_identity_reserved: "The original default identity is reserved.",
  retired_workspace: "This workspace identity has been retired.",
  workspace_read_only: "The selected vault cannot grant write access.",
  previous_revision_contains_retired_workspace: "The previous revision contains a retired workspace.",
  configuration_changed: "Another request saved newer settings. Review the refreshed settings.",
  invalid_credentials: "Check your administrator password.",
  state_unavailable: "Application state is unavailable. Check the state database and continuity file on the host.",
};
let csrf;
let snapshot;
let draft;
let busy = false;
let refreshing = false;
let refreshRequested = false;
let generation = 0;
let deadline = 0;
let expiration;

get("heading").textContent = integration ? "Integrations" : "Settings";
if (upgrade) get("signin").href = "./?open=upgrade";
document.title = `VaultBridge ${get("heading").textContent}`;

async function request(action, data) {
  const post = data !== undefined;
  const response = await fetch("./api/" + action, {
    method: post ? "POST" : "GET", credentials: "same-origin", cache: "no-store", redirect: "error",
    headers: {
      "X-VaultBridge-Account-Request": "1",
      ...(csrf ? {"X-VaultBridge-Account-CSRF": csrf} : {}),
      ...(post ? {"Content-Type": "application/json"} : {}),
    },
    ...(post ? {body: JSON.stringify(data)} : {}),
  });
  if (response.status === 401 || response.status === 403) throw Error("authentication_required");
  const result = await response.json();
  if (!response.ok) throw Error(errors[result.detail] ?? result.detail ?? "The request failed.");
  return result;
}

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function field(parent, title, control) {
  const label = element("label", title + " ");
  label.append(control);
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
  list.replaceChildren();
  for (const space of draft.spaces) {
    const panel = element("fieldset");
    const id = space.space_id;
    panel.append(element("legend", id));
    const validation = snapshot.validation[id];
    panel.append(element("p", (validation ?? "Awaiting validation") + " · " +
      (snapshot.active?.spaces.some(item => item.space_id === id) ? "Active workspace" : "Pending workspace")));
    panel.append(element("p", space.root), element("p", space.semantic_data_path));
    const name = element("input");
    name.maxLength = 128;
    name.value = space.label ?? "";
    name.oninput = () => {
      if (name.value) space.label = name.value;
      else delete space.label;
    };
    field(panel, "Display name", name);
    selector(panel, "Read", {allow: "Allowed", deny: "Denied"}, space.read, value => { space.read = value; });
    selector(panel, "Write", {allow: "Allowed", deny: "Denied"}, space.write, value => { space.write = value; });
    checkbox(panel, "Semantic index", space.indexing === "enabled", enabled => {
      space.indexing = enabled ? "enabled" : "disabled";
    });
    const policies = element("details");
    policies.append(element("summary", "Workspace capabilities"));
    for (const [id, title] of Object.entries(capabilities)) {
      checkbox(policies, title, space.capabilities.includes(id), enabled => {
        space.capabilities = enabled ? [...space.capabilities, id] : space.capabilities.filter(value => value !== id);
      });
    }
    for (const [id, title] of Object.entries({obsidian_wikilink: "Obsidian links", markdown_link: "Markdown links"})) {
      checkbox(policies, title, space.dialects.includes(id), enabled => {
        space.dialects = enabled ? [...space.dialects, id] : space.dialects.filter(value => value !== id);
      });
    }
    panel.append(policies);
    const detach = element("button", "Detach from draft");
    detach.type = "button";
    detach.onclick = () => {
      draft.spaces = draft.spaces.filter(item => item !== space);
      renderWorkspaces();
    };
    panel.append(detach);
    list.append(panel);
  }
  if (!draft.spaces.length) list.append(element("p", "No workspaces are attached."));
}

function renderGrants() {
  const grants = get("grants");
  grants.replaceChildren();
  for (const grant of snapshot.expansion ?? []) {
    const label = `${grant.workspace} / ${grant.transport.toUpperCase()} / ${grant.operation}`;
    const control = checkbox(grants, label, false, () => {});
    control.value = JSON.stringify(grant);
  }
  get("expand").disabled = !grants.querySelector("input");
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
  const {active, saved, preview, queued, error, validation} = snapshot;
  const space = revision.spaces[0];
  const available = validation.default === "available";
  const guidance = get("revisions");
  if (!available) {
    guidance.textContent = "Workspace unavailable. Stop and verify the original mounts and storage approval on the host.";
  } else if (!access) {
    guidance.textContent = "Cannot verify workspace access. Check VaultBridge startup and the index on the host, then reload. Your account remains accessible.";
  } else if (error) {
    guidance.textContent = "Activation failed. Check the original storage and saved configuration before retrying.";
  } else if (preview) {
    guidance.textContent = "Review the v1.6.0 paths and restrictions. Saving keeps your existing keys and permissions.";
  } else if (queued) {
    guidance.textContent = `Revision ${saved.number} is queued. Restart VaultBridge to activate this revision.`;
  } else if (saved) {
    guidance.textContent = `Saved revision ${saved.number}. Select Activate at next restart to queue it. The original configuration is still in use.`;
  } else {
    guidance.textContent = `Active revision ${active.number}. Check your existing clients.`;
  }

  const summary = get("upgrade-summary");
  summary.replaceChildren(element("h3", `default · storage ${available ? "verified" : "unavailable"}`));
  const line = (name, value) => {
    const row = element("p");
    row.append(element("strong", name + " "), value || "None");
    summary.append(row);
  };
  line("Vault", space.root);
  line("Semantic index", `${space.semantic_data_path} · ${space.indexing}`);
  const policy = value => value === "allow" ? "allowed" : "denied";
  line("Workspace policy", `Read ${policy(space.read)} · Write ${policy(space.write)}`);
  line("Configured capabilities", space.capabilities.map(id => capabilities[id] ?? id).join(", "));
  line("Links", space.dialects.map(id => id === "obsidian_wikilink" ? "Obsidian" : "Markdown").join(", "));
  line("Features", Object.entries(features).map(([id, title]) =>
    `${title} ${revision.features[id] ? "on" : "off"}`).join(" · "));
  line("REST permissions", revision.permissions.rest.default?.map(id => capabilities[id] ?? id).join(", "));
  const wikilinks = revision.permissions.mcp_dialects.default?.includes("obsidian_wikilink");
  const tools = revision.permissions.mcp_tools.default?.filter(name =>
    wikilinks || (name !== "note_links" && name !== "note_backlinks"));
  line("MCP tools", tools?.join(", "));
  if (revision.features.mcp_http_enabled) {
    line("MCP hosts", revision.hosts.join(", "));
    line("MCP origins", revision.origins.join(", "));
  }
  get("import").hidden = !preview || !available;
  get("baseline-label").hidden = get("preview").hidden = true;
  get("settings").hidden = get("discard").hidden = true;
  get("activation").hidden = !saved || queued || !available;
  get("upgrade-check").textContent = {
    note: "In the Dashboard, select an existing note to verify its contents.",
    "no-read": "The imported policy keeps note reading disabled. Verify the paths and permissions above.",
    "no-list": "The imported policy keeps note listing disabled. Verify the paths and permissions above.",
    empty: "No notes were listed. Verify the vault path and original Markdown on the host.",
  }[access] ?? "";
  get("upgrade-next").hidden = !!preview || !available || !access || !!error;
}

function render(access) {
  const {active, saved, preview, queued, error, previous, mode} = snapshot;
  draft = structuredClone(saved ?? active);
  get("management").hidden = false;
  get("revisions").textContent = [
    active ? `Active revision ${active.number}.` : "Deployment configuration is active.",
    saved ? `Saved revision ${saved.number}.` : "",
    queued ? "Restart VaultBridge from its host or container to activate the saved revision." : "",
    error ? `Activation rejected (${error}).` : "",
  ].filter(Boolean).join(" ");
  get("import").hidden = !preview;
  get("baseline").value = snapshot.baseline;
  get("baseline").disabled = snapshot.baseline_fixed;
  get("baseline-label").hidden = mode === "fresh";
  get("confirm-mounts").checked = false;
  get("settings").hidden = integration || !draft;
  get("integrations").hidden = !integration || !draft;
  get("activation").hidden = !draft;
  get("activate").disabled = !saved || queued;
  get("discard").hidden = !saved;
  get("recover").hidden = !previous;
  const guided = guidedRevision(snapshot);
  if (upgrade) get("heading").textContent = guided ? "Upgrade VaultBridge" : "Settings";
  get("upgrade-summary").hidden = !guided;
  get("upgrade-next").hidden = true;
  get("preview").hidden = false;
  if (guided) return renderUpgrade(guided, access);
  if (preview) {
    get("preview").textContent = JSON.stringify({
      workspaces: preview.spaces, features: preview.features, mount_allowlist: preview.mounts,
      machine_permissions: preview.permissions, mcp_tools: preview.tools, validation: snapshot.validation,
    }, null, 2);
    return;
  }
  if (!draft) return;
  for (const select of document.querySelectorAll(".operator-mount")) {
    select.replaceChildren(element("option", ""));
    for (const path of snapshot.operator_mounts) select.append(element("option", path));
  }
  renderWorkspaces();
  get("features").replaceChildren();
  for (const [name, title] of Object.entries(features)) {
    checkbox(get("features"), title, draft.features[name], enabled => { draft.features[name] = enabled; });
  }
  get("hosts").value = draft.hosts.join("\n");
  get("origins").value = draft.origins.join("\n");
  get("credential-source").textContent = draft.external_keys ? "Operator-managed machine keys."
    : draft.provisioned ? "Application-managed machine key." : "No machine key is provisioned.";
  get("provision").hidden = mode !== "fresh" || draft.external_keys || active?.provisioned;
  get("retain").hidden = mode === "fresh" || snapshot.decisions.length > 0;
  get("dismiss").hidden = get("retain").hidden;
  const mcp = draft.features.mcp_http_enabled && draft.mcp_rules_approved && (draft.external_keys || draft.provisioned);
  get("permission-summary").textContent = mcp ? "This revision meets the MCP HTTP configuration requirements."
    : "MCP HTTP requires enablement, machine credentials and exact Host and Origin rules.";
  get("machine-permissions").textContent = JSON.stringify({
    grants: draft.permissions, tools: draft.tools, decisions: snapshot.decisions,
  }, null, 2);
  renderGrants();
}

function clear() {
  generation++;
  clearTimeout(expiration);
  deadline = 0;
  refreshRequested = false;
  csrf = snapshot = draft = undefined;
  get("management").hidden = true;
  if (upgrade) get("heading").textContent = "Settings";
  for (const id of ["preview", "upgrade-summary", "upgrade-check", "workspaces", "features", "machine-permissions", "grants",
    "revisions", "credential-source", "permission-summary", "status"]) get(id).replaceChildren();
  get("attach").reset();
  for (const select of document.querySelectorAll(".operator-mount")) select.replaceChildren();
  get("confirm-mounts").checked = false;
  get("hosts").value = get("origins").value = get("key").value = get("current").value = "";
  get("key-result").hidden = true;
}

function expire() {
  clear();
  get("signin").hidden = false;
  get("status").textContent = "Sign in as the administrator to manage VaultBridge.";
}

function live(current) {
  if (current !== generation || document.hidden) return false;
  if (Date.now() < deadline) return true;
  expire();
  return false;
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
    const result = await request("configuration?baseline=" + encodeURIComponent(baseline));
    const access = await upgradeAccess(result, current);
    if (!live(current)) return;
    snapshot = result;
    get("status").textContent = "";
    get("signin").hidden = true;
    render(access);
  } catch (error) {
    if (current === generation) {
      if (error.message === "authentication_required") return expire();
      clear();
      get("status").textContent = error.message;
    }
  } finally {
    refreshing = false;
    if (refreshRequested) {
      refreshRequested = false;
      if (current !== generation || baseline !== get("baseline").value) void refresh();
    }
  }
}

async function mutate(action, data = {}) {
  if (busy || !snapshot || !live(generation)) return;
  const current = generation;
  busy = true;
  get("key").value = "";
  get("key-result").hidden = true;
  get("status").textContent = "Validating…";
  try {
    const result = await request(action, {...data, serial: snapshot.serial});
    const access = await upgradeAccess(result, current);
    if (!live(current)) return;
    snapshot = result;
    render(access);
    get("status").textContent = "Changes saved.";
    if (result.machine_key) {
      get("key").value = result.machine_key;
      get("key-result").hidden = false;
      get("key").select();
      delete result.machine_key;
    }
  } catch (error) {
    if (live(current)) {
      if (error.message === "authentication_required") return expire();
      get("status").textContent = error.message;
    }
  } finally {
    busy = false;
    get("current").value = "";
    if (refreshRequested) {
      refreshRequested = false;
      void refresh();
    }
  }
}

function lines(id) {
  return get(id).value.split("\n").map(line => line.trim()).filter(Boolean);
}

function save() {
  const {spaces, features} = draft;
  const mounts = [...new Set(spaces.flatMap(space => [space.root, space.semantic_data_path]))].sort();
  return mutate("save", {spaces, features, hosts: lines("hosts"), origins: lines("origins"), mounts});
}

get("baseline").onchange = () => void refresh();
get("import-button").onclick = () => {
  if (!get("confirm-mounts").checked) {
    get("status").textContent = "Confirm the mount allowlist before importing.";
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
};
get("save").onclick = get("save-rules").onclick = () => void save();
get("activate").onclick = () => void mutate("activate");
get("discard").onclick = () => void mutate("discard");
get("recover").onclick = () => void mutate("recover_configuration");
get("provision").onclick = () => void mutate("provision", {current: get("current").value});
for (const decision of ["retain", "dismiss", "expand"]) {
  get(decision).onclick = () => void mutate("permissions", {
    decision, current: get("current").value,
    grants: decision === "expand" ? [...get("grants").querySelectorAll(":checked")].map(input => JSON.parse(input.value)) : [],
  });
}

if (window.isSecureContext && window.top === window.self && "BroadcastChannel" in window) {
  const changes = new BroadcastChannel(accountChannel);
  changes.addEventListener("message", event => {
    if (event.data === "changing") clear();
    if (event.data === "settled") void refresh();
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
