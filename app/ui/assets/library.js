import { button, dashboardPage, el, icon, link, setupNavigation } from "./navigation.js";
import {
  captureChoices, captureRestriction, createQuickCapture, settingsSerial, workspaceDiscovery, workspaceName,
} from "./quick-capture.js";
import { showCoverage } from "./coverage.js";
import { render as renderHygiene } from "./hygiene.js";
import { markdown } from "./markdown.js";

const $ = (selector) => document.querySelector(selector);
const main = $("main"),
  drawer = $("#drawer"),
  dialog = $("#quick-capture");
const scope = $("#scope");
const base = new URL("../", location.href);
const channelName = "vaultbridge.admin-account.v1";
let page = "Home",
  spaces = null,
  retryPreferences = false,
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
  captureMessage = "";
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
const workspaces = workspaceDiscovery(request, showDiscovery);
const capture = createQuickCapture(session, base, {
  headers,
  reconcilePreferences,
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
  if (!spaces) {
    resumeCapture = true;
    return;
  }
  if (captureMessage) {
    navigate("Home");
    history.replaceState(null, "", location.pathname);
    return;
  }
  if (drawer.open) drawer.close();
  capture.show(true, spaces);
  const choice = dialog.querySelector("select");
  choice.parentElement.hidden = spaces.length === 1;
  $(".destination").textContent = inbox;
  dialog.showModal();
  (spaces.length === 1 ? dialog.querySelector("input") : choice).focus();
}
dialog.oncancel = (event) => {
  event.preventDefault();
  closeCapture();
};
for (const control of dialog.querySelectorAll('[data-action="close"]')) control.onclick = closeCapture;

function readDestination() {
  page = dashboardPage() ?? "Home";
  resumeCapture = location.hash === "#quick-capture";
}

function clear(reason = "Check your account to continue.") {
  epoch++;
  snapshot = null;
  clearTimeout(expiration);
  active?.abort();
  navigation.hide();
  dialog.close();
  capture.reset();
  dialog.hidden = true;
  $(".destination").textContent = "";
  spaces = null;
  retryPreferences = false;
  workspaces.clear();
  captureMessage = "";
  scope.replaceChildren();
  selected = query = folder = searchFolder = "";
  note = null;
  readDestination();
  message(main, reason);
  main.append(link("Open account", "./account/"), button("Retry", restore, "link"));
}
async function request(action, body, signal) {
  const expected = snapshot;
  if (!session.check()) throw Error();
  if (retryPreferences && action !== "spaces") void workspaces.refresh();
  const response = await fetch("./account/api/" + action, {
    method: body === undefined ? "GET" : "POST",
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
  if (action !== "spaces") reconcilePreferences(response);
  if (!response.ok) throw Error(result.detail);
  if (action === "spaces") return { ...result, serial: settingsSerial(response) };
  return result;
}
function showSpaces(choices) {
  spaces = choices;
  scope.hidden = spaces.length < 2;
  if (!scope.hidden) {
    scope.replaceChildren(
      new Option("Choose workspace", ""),
      ...spaces.map((s) => new Option(workspaceName(s), s.space_id)),
    );
    scope.value = selected;
  }
}

function reconcilePreferences(response, detail) {
  const serial = settingsSerial(response);
  void workspaces.refresh(!serial && detail === "capture_disabled" ? undefined : serial);
}

// A notification carries no settings or authority. Keep drafts and the selected ID intact.
function showDiscovery(discovery) {
  if (!session.check()) return;
  if (!discovery && !spaces) return clear("Account or workspace state unavailable.");
  // Keep IDs and drafts, but don't advertise stale preferences. Retry on the next user action.
  retryPreferences = !discovery;
  const choices = discovery ? captureChoices(discovery)
    : spaces.map(space => ({ ...space, label: undefined, reason: "Workspace access unavailable." }));
  // Only the first accepted discovery selects a sole workspace. Navigation can happen earlier.
  const initial = spaces === null;
  if (initial) selected = choices.length === 1 ? choices[0].space_id : "";
  showSpaces(choices);
  if (initial) {
    navigate(page, false);
    if (resumeCapture) {
      resumeCapture = false;
      openCapture();
    }
  } else {
    showPreferences();
    if (dialog.open) capture.show(true, spaces);
  }
}

function showPreferences() {
  captureMessage = captureRestriction(spaces, selected);
  navigation.show(!captureMessage, page, spaces.length > 1 ? selected : "");
  const name = main.querySelector(".workspace-name");
  if (name) {
    name.textContent = spaces.find(space => space.space_id === selected)?.label ?? "";
    name.hidden = !name.textContent;
  }
  const reason = main.querySelector(".capture-reason");
  if (reason) {
    reason.textContent = captureMessage;
    reason.hidden = !captureMessage;
  }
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
    await workspaces.refresh();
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
  showCoverage(facts, result, ids, spaces.length > 1);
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
function notePath({space_id, path}) {
  return spaces.length > 1 ? space_id + " / " + path : path;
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
    const directory = el("small", path.includes("/") ? path.slice(0, path.lastIndexOf("/")) : "Vault root");
    directory.prepend(icon("folder"));
    node.append(icon("Notes"), el("span", name), directory, el("time", time));
  } else {
    node.append(el("span", name), el("small", notePath(identity)));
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
  parent.classList.add("home");
  const search = searchField("");
  search.field.required = true;
  search.form.onsubmit = (event) => {
    event.preventDefault();
    query = search.field.value;
    searchFolder = "";
    mode = "Literal";
    navigate("Search");
  };
  const lists = el("div", "", "home-lists");
  parent.append(search.form);
  parent.append(el("p", "", "capture-reason"));
  parent.append(lists);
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
    lists.append(group);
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
    const meta = el("div", notePath(identity), "meta");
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
function navigate(name, focus = true, searchScope) {
  if (!session.check()) return;
  page = name;
  if (!spaces) {
    resumeCapture = false;
    if (location.hash === "#quick-capture") history.replaceState(null, "", location.pathname);
    return;
  }
  if (retryPreferences) void workspaces.refresh();
  active?.abort();
  active = new AbortController();
  if (drawer.open) drawer.close();
  if (dashboardPage() && dashboardPage() !== page) history.replaceState(null, "", location.pathname);
  document.title = name + " · VaultBridge";
  const wrap = el("div", "", "wrap"),
    head = el("div", "", "between");
  head.append(el("h1", name));
  wrap.append(head);
  main.replaceChildren(wrap);
  if (!selected) {
    wrap.append(
      el("p", spaces.length ? "Choose a workspace above to continue." : "No readable workspace available."),
    );
    wrap.append(el("p", "", "capture-reason"));
  } else if (page === "Notes") {
    main.replaceChildren();
    browse();
  } else if (page === "Home") {
    wrap.append(el("p", "", "meta workspace-name"));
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
  showPreferences();
  window.scrollTo(0, 0);
  if (focus) main.focus({ preventScroll: true });
}

const navigation = setupNavigation({
  onNavigate(name) {
    if (name === "Notes" && drawer.open) note = null;
    navigate(name);
  },
  onCapture: openCapture,
});
$("#heading").prepend(icon("plus"));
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
  if (event.key === "c" && !captureMessage) {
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
  if (!spaces) return readDestination();
  if (location.hash === "#quick-capture") openCapture();
  else if (dashboardPage()) navigate(dashboardPage());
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
    if (session.check() && Number.isSafeInteger(event.data?.preferences)) void workspaces.refresh(event.data.preferences);
  };
  window.addEventListener("pagehide", () => clear());
  window.addEventListener("pageshow", restore);
  document.addEventListener("visibilitychange", () => (document.hidden ? clear() : void restore()));
} else clear("Use the configured HTTPS address in a supported browser.");
