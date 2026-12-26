import { setTheme } from "./theme.js";
import { createQuickCapture } from "./quick-capture.js";
import { showCoverage } from "./coverage.js";
import { render as renderHygiene } from "./hygiene.js";
import { markdown } from "./markdown.js";

const paths = {
  recent: "M3 11A9 9 0 1 1 5 18M3 5V11H9M12 7V12L16 14",
  Home: "M3 10 12 3 21 10V21H15V14H9V21H3Z",
  Notes: "M4 3H16L20 7V21H4ZM14 3V9H20M8 13H16M8 17H14",
  Search: "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M15 15 21 21",
  Inbox: "M2 13 6 4H18L22 13V20H2ZM2 13H8L10 16H14L16 13H22",
  Relationships:
    "M15 5a3 3 0 1 1 6 0 3 3 0 1 1-6 0M2 12a3 3 0 1 1 6 0 3 3 0 1 1-6 0M15 19a3 3 0 1 1 6 0 3 3 0 1 1-6 0M8 11 15 6M8 13 15 18",
  Hygiene: "M12 2 21 6V12Q20 19 12 22Q4 19 3 12V6ZM8 12 11 15 16 9",
  Integrations: "M9 15 15 9M12 6 15 3A4 4 0 0 1 21 9L17 13M7 11 3 15A4 4 0 0 0 9 21L12 18",
  Settings: "M3 7H6M10 7H21M3 17H14M18 17H21M6 7a2 2 0 1 1 4 0 2 2 0 1 1-4 0M14 17a2 2 0 1 1 4 0 2 2 0 1 1-4 0",
  plus: "M12 5V19M5 12H19",
  moon: "M21 14A9 9 0 0 1 10 3Q7 17 21 14Z",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 1V3M12 21V23M1 12H3M21 12H23M4 4 6 6M18 18 20 20M4 20 6 18M18 6 20 4",
  menu: "M3 5H21M3 12H21M3 19H21",
  close: "M5 5 19 19M5 19 19 5",
  folder: "M2 5H9L11 7H22V20H2Z",
  arrow: "M3 12H20M14 6 20 12 14 18",
  date: "M3 5H21V21H3ZM7 3V7M17 3V7M3 10H21",
  vault: "M3 7 12 2 21 7 12 12ZM3 12 12 17 21 12M3 17 12 22 21 17",
};
paths.bridge =
  "M1 40 Q80 26 159 40 M1 43 Q80 29 159 43 M37 35V4 M40 35V4 M120 35V4 M123 35V4 M1 39 Q25 31 38 6 Q80 49 122 6 Q135 31 159 39 M16 32V37 M27 22V36 M50 17V34 M60 23V33 M70 27V33 M80 28V33 M90 27V33 M100 23V33 M110 17V34 M133 22V36 M144 32V37";

const $ = (selector) => document.querySelector(selector);
const main = $("main"),
  rail = $("aside"),
  drawer = $("#drawer"),
  dialog = $("#quick-capture");
const scope = $("#scope"),
  header = $("header");
const base = new URL("../", location.href);
const channelName = "vaultbridge.admin-account.v1";
const groups = {
  Workspace: ["Home", "Notes", "Search", "Inbox"],
  Knowledge: ["Relationships", "Hygiene"],
  Manage: ["Integrations", "Settings"],
};
let page = "Home",
  spaces = [],
  selected = "",
  note = null,
  folder = "",
  limit = 50;
let mode = "Literal",
  query = "",
  searchFolder = "",
  minimum = "0.28",
  searchLimit = 10;
let epoch = 0,
  snapshot = null,
  expiration,
  deadline,
  active,
  captureEnabled = false;
let resumeCapture = location.hash === "#quick-capture";
const inbox = "Inbox/Captures";
const errors = {
  scope_not_allowed: "Access denied for this workspace.",
  invalid_request: "Check the filters and input limits.",
  space_unavailable: "Workspace unavailable.",
  capability_unavailable: "This operation is unavailable in this workspace.",
  semantic_unavailable: "Semantic search unavailable. Check indexing in Settings.",
  invalid_path: "Invalid or unavailable path.",
  note_not_found: "Note not found.",
  size_limit: "The size limit was exceeded.",
  invalid_scope: "Select an authorized workspace.",
  try_again: "Busy. Try again shortly.",
};

function el(tag, text = "", cls = "") {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  return node;
}
function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg"),
    path = document.createElementNS(ns, "path");
  svg.setAttribute("viewBox", name === "bridge" ? "0 0 160 44" : "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  if (name === "bridge") svg.classList.add("span");
  path.setAttribute("d", paths[name]);
  svg.append(path);
  return svg;
}
function button(text, fn, cls = "") {
  const node = el("button", text, cls);
  node.type = "button";
  node.onclick = fn;
  return node;
}
function link(text, href) {
  const node = el("a", text);
  node.href = href;
  return node;
}
function label(text, field) {
  const node = el("label", text);
  node.append(field);
  return node;
}
function input(value = "", type = "text") {
  const node = el("input");
  node.type = type;
  node.value = value;
  return node;
}
function message(parent, text) {
  const p = el("p", text);
  p.setAttribute("role", "status");
  parent.replaceChildren(p);
}
function row(parent, title, detail, action) {
  const group = el("div", "", "setting");
  group.append(icon(action ? "Integrations" : "vault"), el("h3", title), el("p", detail));
  if (action) group.append(action);
  parent.append(group);
}

const session = {
  get epoch() {
    return epoch;
  },
  get snapshot() {
    return snapshot;
  },
  check(expected = snapshot) {
    return !!snapshot && expected === snapshot && !document.hidden && Date.now() < deadline;
  },
  locked: (fn) => navigator.locks.request(channelName, fn),
  unauthorized(expected) {
    if (expected === snapshot) clear();
  },
};
function headers() {
  return {
    "Content-Type": "application/json",
    "X-VaultBridge-Account-Request": "1",
    "X-VaultBridge-Account-CSRF": snapshot.csrf,
  };
}
const capture = createQuickCapture(session, base, {
  headers,
  saved(space) {
    if (space === selected && ["Home", "Inbox", "Notes"].includes(page)) navigate(page, false);
  },
});

function closeCapture() {
  dialog.close();
  capture.show(false, []);
  if (location.hash === "#quick-capture") history.replaceState(null, "", location.pathname);
}
function openCapture() {
  if (!session.check() || dialog.open) return;
  if (!captureEnabled || !spaces.length) {
    navigate("Settings");
    $(".wrap").prepend(el("p", "Quick Capture is unavailable. Check workspace access and feature settings."));
    return;
  }
  if (drawer.open) drawer.close();
  capture.show(true, spaces);
  const choice = dialog.querySelector("select");
  choice.parentElement.hidden = spaces.length === 1;
  $(".destination").textContent = (spaces.length === 1 ? selected + " / " : "") + inbox;
  dialog.showModal();
  (spaces.length === 1 ? dialog.querySelector("input") : choice).focus();
}
dialog.oncancel = (event) => {
  event.preventDefault();
  closeCapture();
};
drawer.onclose = () => document.body.prepend(rail);

function clear(reason = "Check your account to continue.") {
  epoch++;
  snapshot = null;
  clearTimeout(expiration);
  active?.abort();
  drawer.close();
  dialog.close();
  capture.reset();
  dialog.hidden = true;
  $(".destination").textContent = "";
  spaces = [];
  scope.replaceChildren();
  $("#workspace").textContent = "";
  selected = query = folder = searchFolder = "";
  note = null;
  page = "Home";
  header.hidden = rail.hidden = true;
  message(main, reason);
  main.append(link("Open account", "./account/"), button("Retry", restore, "link"));
}
async function request(action, body, signal) {
  const expected = snapshot;
  if (!session.check()) throw Error();
  const response = await fetch("./account/api/" + action, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify(body),
    cache: "no-store",
    credentials: "same-origin",
    redirect: "error",
    signal,
  });
  if (response.status === 401 && snapshot === expected) clear();
  const result = await response.json();
  if (!session.check(expected)) throw Error();
  if (!response.ok) throw Error(result.detail);
  return result;
}
async function restore() {
  if (document.hidden) return;
  clear("Checking your account…");
  const current = epoch,
    started = Date.now();
  try {
    const response = await fetch("./account/api/status", {
      cache: "no-store",
      credentials: "same-origin",
      redirect: "error",
      headers: { "X-VaultBridge-Account-Request": "1" },
    });
    const data = await response.json();
    if (epoch !== current || document.hidden) return;
    if (data.detail === "state_unavailable") {
      clear("Check account setup and storage on the host. If setup already ran, recover the original state and continuity record. Do not initialize again.");
      return;
    }
    if (!response.ok) throw Error();
    if (["login", "setup"].includes(data.phase)) {
      location.replace("./account/?open=" + (resumeCapture ? "capture" : "home"));
      return;
    }
    deadline = started + data.expires_in * 1000;
    if (
      data.phase !== "account" ||
      !/^[0-9a-f]{64}$/.test(data.csrf) ||
      !Number.isFinite(deadline) ||
      deadline <= Date.now()
    )
      throw Error();
    snapshot = data;
    expiration = setTimeout(() => clear("Session check required."), Math.min(deadline - Date.now(), 2147483647));
    const discovery = await request("spaces", {});
    if (current !== epoch) return;
    spaces = discovery.spaces;
    captureEnabled = discovery.capture;
    for (const control of document.querySelectorAll('[data-action="capture"]')) {
      control.disabled = !captureEnabled || !spaces.length;
      control.title = control.disabled ? "Capture is unavailable. Check Settings." : "";
    }
    selected = spaces.length === 1 ? spaces[0].space_id : "";
    scope.replaceChildren(
      new Option("Choose workspace", ""),
      ...spaces.map((s) => new Option(s.space_id, s.space_id)),
    );
    scope.hidden = spaces.length < 2;
    $("#workspace").replaceChildren(icon("vault"), selected || "VaultBridge");
    rail.hidden = header.hidden = false;
    navigate(page, false);
    if (resumeCapture) {
      resumeCapture = false;
      openCapture();
    }
  } catch {
    if (current === epoch) clear("Account or workspace state unavailable.");
  }
}

function run(parent, work) {
  const signal = active.signal;
  message(parent, "Loading…");
  const send = async (action, data) => {
    const result = await request(action, data, signal);
    signal.throwIfAborted();
    return result;
  };
  return work(send).catch((error) => {
    if (!signal.aborted)
      message(
        parent,
        Object.hasOwn(errors, error.message) ? errors[error.message] : "Unable to complete this request.",
      );
  });
}
function coverage(parent, result, ids) {
  const details = el("details");
  details.append(
    el(
      "summary",
      (result.state === "partial" ? "Partial" : "Complete") +
        " coverage" +
        (result.result_limited ? " · Result limit reached" : ""),
    ),
  );
  const facts = el("div");
  showCoverage(facts, result, ids);
  details.append(facts);
  details.open = result.state === "partial";
  parent.append(details);
}
function openNote(identity) {
  if (selected !== identity.space_id) {
    selected = scope.value = identity.space_id;
    folder = "";
  }
  note = identity;
  navigate("Notes");
}
function matchButton(item, style) {
  const { identity, title, modified, snippet } = item;
  const node = button("", () => openNote(identity), style);
  const path = identity.path,
    name = title || path.split("/").pop();
  const time =
    modified && !isNaN(Date.parse(modified))
      ? new Date(modified).toLocaleDateString(undefined, { month: "short", day: "numeric" })
      : "";
  if (style === "doc") {
    const directory = el("small", path.includes("/") ? path.slice(0, path.lastIndexOf("/")) : identity.space_id);
    directory.prepend(icon("folder"));
    node.append(icon("Notes"), el("span", name), directory, el("time", time));
  } else {
    node.append(el("span", name), el("small", identity.space_id + " / " + path));
    if (style === "result") {
      if (item.heading) node.append(el("small", item.heading));
      if (snippet) node.append(el("p", snippet));
      if (Number.isFinite(item.score))
        node.append(
          el(
            "small",
            "Score " + item.score + " · Semantic " + item.semantic_score + " · Literal " + item.lexical_score,
          ),
        );
    }
  }
  if (note?.space_id === identity.space_id && note.path === path) node.classList.add("on");
  return node;
}
function listing(parent, directory, count, style, first) {
  const spaces = [selected];
  run(parent, async (send) => {
    const result = await send("list", { spaces, limit: count, ...(directory ? { folder: directory } : {}) });
    parent.replaceChildren(...result.items.map((item) => matchButton(item, style)));
    if (!result.items.length) message(parent, "No notes found.");
    if (style !== "doc" || result.state !== "complete") coverage(parent, result, spaces);
    if (first && result.items.length) first(result.items[0].identity);
  });
}
function home(parent) {
  const search = searchField("");
  search.form.onsubmit = (event) => {
    event.preventDefault();
    query = search.field.value;
    searchFolder = "";
    mode = "Literal";
    navigate("Search");
  };
  parent.append(search.form);
  for (const [title, dest, directory, count] of [
    ["Recently modified", "Notes", "", 5],
    ["Inbox", "Inbox", inbox, 3],
  ]) {
    const group = el("section"),
      head = el("div", "", "between"),
      list = el("div");
    const heading = el("h2", title);
    heading.prepend(icon(directory ? "Inbox" : "recent"));
    const all = button(
      "View all",
      () => {
        folder = "";
        note = null;
        navigate(dest);
      },
      "link",
    );
    all.append(icon("arrow"));
    head.append(heading, all);
    group.append(head, list);
    parent.append(group);
    listing(list, directory, count, "doc");
  }
}

function read(article, identity) {
  const { space_id: space, path } = identity;
  run(article, async (send) => {
    const data = await send("read", { space, path });
    if (data.space_id !== space || data.result.path.replaceAll("\\", "/") !== path) throw Error();
    const outgoing = await send("links", { space, path }).catch(() => null);
    if (!article.isConnected || !session.check()) return;
    const back = button(
      "← All notes",
      () => {
        $(".split").classList.remove("reading");
        $(".entry")?.focus();
      },
      "mobile link",
    );
    const meta = el("div", space + " / " + path, "meta");
    meta.prepend(icon("folder"));
    const raw = el("details");
    raw.append(el("summary", "Raw Markdown"), el("pre", data.result.content));
    article.replaceChildren(back, meta);
    const body = data.result.content.slice(data.result.frontmatter?.length || 0);
    if (!/^# /m.test(body)) article.append(el("h1", data.result.title || path.split("/").pop()));
    article.append(
      markdown(body, path, outgoing?.result.links || [], (target) => openNote({ space_id: space, path: target })),
      raw,
      button("Relationships →", () => navigate("Relationships"), "link"),
    );
  });
}
function browse() {
  const split = el("div", "", "split" + (note ? " reading" : ""));
  const list = el("div", "", "list"),
    rows = el("div"),
    article = el("article");
  const form = el("form"),
    directory = input(folder),
    count = input(limit, "number");
  directory.placeholder = "All folders";
  count.min = 1;
  count.max = 100;
  count.required = true;
  form.append(label("Folder", directory), label("Limit", count), el("button", "Browse", "link"));
  form.onsubmit = (event) => {
    event.preventDefault();
    folder = directory.value;
    limit = count.valueAsNumber;
    note = null;
    navigate("Notes");
  };
  list.append(el("h2", "Notes"), form, rows);
  split.append(list, article);
  main.append(split);
  listing(rows, folder, limit, "entry", (first) => {
    if (note) return;
    note = first;
    rows.querySelector(".entry").classList.add("on");
    read(article, first);
  });
  if (note) read(article, note);
}

function searchField(value) {
  const form = el("form", "", "field"),
    field = input(value, "search");
  field.placeholder = "Search your notes…";
  field.setAttribute("aria-label", "Search notes");
  form.append(icon("Search"), field, icon("bridge"), el("kbd", "/"));
  return { form, field };
}
function search(parent, searchScope = [selected]) {
  const { form, field } = searchField(query);
  field.required = mode !== "Query";
  const tabs = el("div", "", "tabs"),
    filters = el("div", "", "filters"),
    results = el("section");
  const directory = input(searchFolder),
    count = input(searchLimit, "number"),
    score = input(minimum, "number");
  const predicates = el("textarea");
  predicates.placeholder = '{"tags":["project"],"metadata":[{"key":"status","operator":"exists"}]}';
  count.min = 1;
  count.max = 100;
  count.required = true;
  score.min = 0;
  score.max = 1;
  score.step = "any";
  score.required = true;
  const checks = spaces.map((s) => {
    const box = input(s.space_id, "checkbox");
    box.checked = searchScope.includes(s.space_id);
    return box;
  });
  const checkedSpaces = () => checks.filter((box) => box.checked).map((box) => box.value);
  const criteria = el("form");
  criteria.oninput = () => {
    active.abort();
    active = new AbortController();
    results.replaceChildren();
  };
  field.oninput = criteria.oninput;
  if (spaces.length > 1) {
    const choices = el("fieldset");
    choices.append(el("legend", "Search workspaces"), ...checks.map((box) => label(box.value, box)));
    criteria.append(choices);
  }
  for (const name of ["Literal", "Semantic", "Query"]) {
    const tab = button(
      name,
      () => {
        query = field.value;
        searchFolder = directory.value;
        mode = name;
        navigate("Search", true, checkedSpaces());
        $(".tabs .on").focus();
      },
      name === mode ? "on" : "",
    );
    tab.setAttribute("aria-pressed", String(mode === name));
    tabs.append(tab);
  }
  filters.append(label("Folder", directory), label("Result limit", count));
  if (mode === "Semantic") filters.append(label("Minimum score", score));
  if (mode === "Query")
    criteria.append(
      label("Optional Query JSON · tags, metadata, paths, relationships or semantic_text", predicates),
    );
  filters.append(el("button", "Search", "primary"));
  criteria.append(filters);
  parent.append(form, tabs, criteria, results);
  function submit() {
    if (!form.reportValidity() || !criteria.reportValidity()) return;
    query = field.value;
    searchFolder = directory.value;
    searchLimit = count.valueAsNumber;
    minimum = score.value;
    const ids = checkedSpaces();
    const data = { spaces: ids, limit: searchLimit };
    if (!ids.length) return message(results, errors.invalid_scope);
    if (searchFolder) data.folder = searchFolder;
    if (mode === "Query") {
      try {
        const extra = JSON.parse(predicates.value || "{}");
        if (
          !extra ||
          Array.isArray(extra) ||
          typeof extra !== "object" ||
          Object.keys(extra).some(
            (k) => !["tags", "metadata", "paths", "relationships", "semantic_text"].includes(k),
          )
        )
          throw Error();
        Object.assign(data, extra);
      } catch {
        return message(results, "Check the Query JSON fields.");
      }
      if (query) data.literal_text = query;
    } else if (mode === "Literal") data.query = query;
    else {
      data.text = query;
      data.min_score = score.valueAsNumber;
    }
    active.abort();
    active = new AbortController();
    run(results, async (send) => {
      const result = await send({ Query: "query", Literal: "literal", Semantic: "related" }[mode], data);
      results.replaceChildren(el("h2", result.items.length ? result.items.length + " results" : "No results"));
      coverage(results, result, ids);
      results.append(...result.items.map((item) => matchButton(item, "result")));
    });
  }
  form.onsubmit = criteria.onsubmit = (event) => {
    event.preventDefault();
    submit();
  };
  if (query && mode === "Literal") submit();
}

function relationships(parent) {
  const form = el("form", "", "line"),
    path = input(note?.path || "");
  path.required = true;
  form.append(label("Note path", path), el("button", "Inspect", "primary"));
  parent.append(form);
  form.onsubmit = (event) => {
    event.preventDefault();
    note = { space_id: selected, path: path.value };
    navigate(page);
  };
  if (!note) return;
  for (const action of ["links", "backlinks"]) {
    const section = el("section"),
      content = el("div"),
      space = selected;
    section.append(el("h2", action === "links" ? "Outgoing links" : "Backlinks"), content);
    parent.append(section);
    run(content, async (send) => {
      const data = await send(action, { space, path: path.value });
      const rows = data.result[action];
      content.replaceChildren();
      if (!rows.length) message(content, "No links found.");
      for (const item of rows) {
        const target = item.source_path || item.resolved_path;
        const text = [target || item.target, item.heading, item.alias, item.state].filter(Boolean).join(" · ");
        content.append(
          target ? button(text, () => openNote({ space_id: space, path: target }), "link") : el("p", text),
        );
      }
    });
  }
}
function hygiene(parent) {
  const results = el("section");
  const scan = button(
    "Scan workspace",
    () => {
      scan.disabled = true;
      run(results, async (send) => {
        try {
          const data = await send("hygiene", {
            space: selected,
            groups: ["relationships", "isolation", "frontmatter", "aliases"],
            finding_limit: 500,
            duplicate_source_limit: 0,
            semantic_candidates: false,
            inspect_derived_index: false,
          });
          results.replaceChildren();
          renderHygiene(results, data.result);
        } finally {
          scan.disabled = false;
        }
      });
    },
    "primary",
  );
  parent.append(el("p", "Read-only scan of live Markdown, links, aliases and frontmatter."), scan, results);
}
function settings(parent) {
  row(parent, "Administrator", snapshot.username, link("Change password or sign out", "./account/"));
  row(
    parent,
    "Workspaces and features",
    "Review active and pending changes, storage policy and activation.",
    link("Manage configuration", "./account/settings"),
  );
  if (!selected) return;
  const current = spaces.find((s) => s.space_id === selected);
  row(
    parent,
    selected,
    "Indexing " + current.indexing + " · " + current.read_capabilities.join(", ").replaceAll("_", " "),
  );
  const status = el("div"),
    diagnostics = el("div");
  const refreshButton = button("Refresh status", refresh, "link");
  async function refresh() {
    refreshButton.disabled = true;
    const signal = active.signal;
    message(diagnostics, "Checking service…");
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
        if (signal.aborted || !session.check()) return;
        if (typeof health.ok !== "boolean") throw Error();
        diagnostics.replaceChildren();
        row(diagnostics, "Service", health.ok ? "Healthy" : "Check service status");
        // Only implicit default has rich health. Named health reports service status alone.
        if (spaces.length === 1 && current.space_id === "default" && typeof health.vault_exists === "boolean") {
          row(diagnostics, "Vault", health.vault_exists ? health.vault_notes + " notes" : "Unavailable");
          row(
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
        if (!signal.aborted) message(diagnostics, "Health unavailable.");
      });
    const [health, result] = await Promise.all([
      healthRequest,
      run(status, (send) => send("index", { spaces: [current.space_id] })),
    ]);
    refreshButton.disabled = false;
    if (signal.aborted || !session.check() || result === undefined) return;
    status.replaceChildren();
    const unknown = () => row(status, "Semantic index", "Search availability unknown");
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
    row(
      status,
      "Semantic index · " + state,
      (available ? "Search available" : "Search unavailable") + (refreshRequired ? " · Refresh required" : ""),
    );
  }
  parent.append(status, diagnostics, refreshButton);
  refresh();
}
function navigate(name, focus = true, searchScope) {
  if (!session.check()) return;
  active?.abort();
  active = new AbortController();
  page = name;
  if (drawer.open) drawer.close();
  for (const item of rail.querySelectorAll("nav button")) {
    const current = item.textContent === page;
    item.classList.toggle("on", current);
    if (current) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  }
  $("#page").textContent = name;
  document.title = name + " · VaultBridge";
  const wrap = el("div", "", "wrap"),
    head = el("div", "", "between");
  head.append(el("h1", name));
  wrap.append(head);
  main.replaceChildren(wrap);
  if (!selected && !["Settings", "Integrations"].includes(page)) {
    wrap.append(
      el("p", spaces.length ? "Choose a workspace above to continue." : "No readable workspace available."),
    );
  } else if (page === "Notes") {
    main.replaceChildren();
    browse();
  } else if (page === "Home") {
    const date = el(
      "span",
      new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" }),
      "meta date",
    );
    date.prepend(icon("date"));
    head.append(date);
    home(wrap);
  } else if (page === "Search") search(wrap, searchScope);
  else if (page === "Inbox") {
    wrap.append(el("p", "Inbox/Captures · Promote captures with the VaultBridge CLI."));
    const list = el("section");
    wrap.append(list);
    listing(list, inbox, 100, "result");
  } else if (page === "Relationships") relationships(wrap);
  else if (page === "Hygiene") hygiene(wrap);
  else if (page === "Settings") settings(wrap);
  else if (page === "Integrations") {
    row(
      wrap,
      "Machine access",
      "Review machine credentials, permissions and allowed Hosts and Origins.",
      link("Manage integrations", "./account/integrations"),
    );
    row(wrap, "REST API · Bearer API key", new URL("api/v1", base).href);
    row(wrap, "MCP over HTTP · when enabled", new URL("mcp", base).href);
    row(
      wrap,
      "Web Clipper",
      "Copy a clip and paste it into Quick Capture.",
      button("Open Quick Capture", openCapture, "link"),
    );
  }
  window.scrollTo(0, 0);
  if (focus) main.focus({ preventScroll: true });
}

function theme(dark) {
  setTheme(dark);
  const control = $('[data-action="theme"]');
  control.replaceChildren(icon(dark ? "sun" : "moon"), dark ? "Light theme" : "Dark theme");
}
for (const [group, names] of Object.entries(groups)) {
  $("nav").append(el("div", group, "group"));
  for (const name of names) {
    const item = button(name, () => {
      if (name === "Notes" && drawer.open) note = null;
      navigate(name);
    });
    item.prepend(icon(name));
    $("nav").append(item);
  }
}
for (const control of document.querySelectorAll("[data-action]")) {
  const action = control.dataset.action;
  if (action === "capture") {
    control.prepend(icon("plus"));
    control.onclick = openCapture;
  } else if (action === "menu")
    control.onclick = () => {
      drawer.append(rail);
      drawer.showModal();
    };
  else if (action === "close") control.onclick = () => (dialog.open ? closeCapture() : drawer.close());
  else if (action === "theme") control.onclick = () => theme(!document.documentElement.classList.contains("dark"));
}
$("#heading").prepend(icon("plus"));
theme(document.documentElement.classList.contains("dark"));
scope.onchange = () => {
  selected = scope.value;
  note = null;
  query = folder = searchFolder = "";
  navigate(page);
};
document.addEventListener("keydown", (event) => {
  if (
    !session.check() ||
    event.defaultPrevented ||
    event.repeat ||
    dialog.open ||
    drawer.open ||
    event.ctrlKey ||
    event.altKey ||
    event.metaKey ||
    event.isComposing ||
    event.target.closest("input,textarea,select,[contenteditable]")
  )
    return;
  if (event.key === "c") {
    event.preventDefault();
    openCapture();
  }
  if (event.key === "/") {
    event.preventDefault();
    if (!$(".field input")) navigate("Search");
    $(".field input")?.select();
  }
});
window.addEventListener("hashchange", () => {
  if (location.hash === "#quick-capture") openCapture();
});
if (
  window.isSecureContext &&
  window.top === window.self &&
  navigator.locks?.request &&
  "BroadcastChannel" in window
) {
  const changes = new BroadcastChannel(channelName);
  changes.onmessage = (event) => {
    if (event.data === "changing") clear();
    if (event.data === "settled") void restore();
  };
  window.addEventListener("pagehide", () => clear());
  window.addEventListener("pageshow", restore);
  document.addEventListener("visibilitychange", () => (document.hidden ? clear() : void restore()));
} else clear("Use the configured HTTPS address in a supported browser.");
