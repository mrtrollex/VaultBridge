import {exact, spaceId} from "./scoped-client.js";

const encoder = new TextEncoder();
const maxContent = 65_536;
const validText = (value, limit) => typeof value === "string" &&
  value.length <= limit && !/[\u0000\uD800-\uDFFF]/u.test(value) && encoder.encode(value).length <= limit;

function parseClip(raw) {
  if (!validText(raw, 512 * 1024)) return null;
  const clip = JSON.parse(raw);
  if (!(exact(clip, ["version", "title", "source"]) || exact(clip, ["version", "title", "source", "content"])) ||
      clip.version !== "vaultbridge-clip/1" ||
      !validText(clip.title, 256) || !clip.title.trim() || /[\r\n]/.test(clip.title) ||
      !validText(clip.source, 2048) || !/^https?:\/\//.test(clip.source) || /[\s\x00-\x1f\x7f\\]/.test(clip.source)) return null;
  const url = new URL(clip.source);
  if (!url.hostname || url.username || url.password || url.port === "0" ||
      !validText(url.href, 2048)) return null;
  const body = Object.hasOwn(clip, "content") ? clip.content : "";
  if (!validText(body, maxContent)) return null;
  // A fence longer than any run in the clip keeps imported Markdown literal.
  let length = 3;
  for (const [run] of body.matchAll(/~+/g)) length = Math.max(length, run.length + 1);
  const fence = "~".repeat(length);
  const content = body.trim() ? fence + "\n" + body + "\n" + fence + "\n" : "";
  return validText(content, maxContent) ? {title: clip.title.trim(), source: url.href, content} : null;
}

const failures = {
  403: {scope_not_allowed: "This space is unavailable for capture. Choose an authorized writable space.",
    invalid_ui_request: "The browser request was rejected."},
  404: {capture_disabled: "Quick Capture is unavailable in this workspace."},
  409: {capability_unavailable: "This space does not support capture. Choose another space.",
    unsafe_destination: "Inbox/Captures is unsafe or unavailable. Check the destination in the vault."},
  413: {size_limit: "This capture exceeds the allowed size."},
  415: {invalid_request: "The browser request was rejected."},
  422: {invalid_request: "Check the title, content, source URL and tags.", invalid_scope: "Choose a Knowledge Space."},
  503: {write_unavailable: "The capture could not be saved. Check the destination and retry explicitly."},
};

export function settingsSerial(response) {
  const serial = Number(response.headers.get("X-VaultBridge-Settings-Serial"));
  return Number.isSafeInteger(serial) ? serial : 0;
}

// Share one discovery across notifications and server responses. Only /spaces confirms
// the displayed state. A newer change during that read can require one more discovery.
export function workspaceDiscovery(request, update) {
  let serial = 0, pending;
  async function read(current) {
    const target = current.latest;
    let result;
    try {
      result = await request("spaces", {});
    } catch (error) {
      if (pending === current && error.message === "authentication_required") {
        pending = undefined;
        throw error;
      }
    }
    if (pending !== current) return;
    pending = undefined;
    if (current.latest > target && current.latest > (result?.serial ?? 0)) return refresh(current.latest);
    const valid = Array.isArray(result?.spaces) && typeof result.capture === "boolean";
    serial = valid ? result.serial : 0;
    update(valid ? result : undefined);
  }
  function refresh(target) {
    if (target !== undefined && target <= serial) return;
    if (pending) {
      pending.latest = Math.max(pending.latest, target ?? 0);
      return pending.promise;
    }
    const current = pending = {latest: target ?? 0};
    current.promise = read(current);
    return current.promise;
  }
  function clear() {
    pending = undefined;
    serial = 0;
  }
  return {refresh, clear};
}

// Discovery reflects the running policy even while the first import awaits activation.
export function workspaceName(space) {
  return space.label ? space.space_id + " · " + space.label : space.space_id;
}

export function captureChoices(discovery) {
  return discovery.spaces.map(space => {
    const access = discovery.capture_access?.[space.space_id];
    let reason = "";
    if (discovery.capture !== true) reason = "Quick Capture is off. Check the active settings.";
    else if (access === "read_only") reason = "This workspace is read-only. Quick Capture requires write access.";
    else if (access === "unsupported") reason = "This workspace does not allow Quick Capture.";
    else if (access !== "allowed") reason = "Quick Capture needs a confirmed writable workspace.";
    return {...space, reason};
  });
}

export function captureRestriction(choices, selected) {
  const space = choices.find(item => item.space_id === selected);
  if (space) return space.reason;
  if (choices.some(item => !item.reason)) return "";
  return choices[0]?.reason ?? "Quick Capture needs a readable, writable workspace.";
}

export function createQuickCapture(session, base, admin) {
  const panel = document.querySelector("#quick-capture"), form = panel.querySelector("form");
  const fields = panel.querySelector("fieldset"), status = panel.querySelector('[role="status"]');
  const [space, title, content, source, tags] = form.querySelectorAll("select, input, textarea");
  const clipboard = panel.querySelector("#capture-clip");
  const checked = panel.querySelector("#capture-reconciled");
  let pending = null;
  // Only an unconfirmed fact survives a session reset in this page. Drafts,
  // choices and identifiers are protected state and never leave memory.
  let unresolved = false;
  let reference = "";

  function controls() {
    fields.disabled = !!pending || unresolved || space.options.length <= 1;
    clipboard.disabled = fields.disabled;
    checked.hidden = !unresolved;
  }

  function unknown() {
    status.textContent = `Save outcome unknown.${reference} Check Inbox/Captures before starting another capture. ` +
      "An absent file alone may not resolve the outcome.";
  }

  function leave() {
    if (pending?.sent) {
      unresolved = true;
      unknown();
    } else if (pending || !unresolved) status.textContent = "";
    pending = null;
    controls();
  }

  function clearDraft() {
    title.value = content.value = source.value = tags.value = clipboard.value = "";
  }

  function reset() {
    leave();
    clearDraft();
    reference = "";
    space.replaceChildren(new Option("Choose a space", ""));
    status.textContent = "";
    controls();
  }

  function show(active, choices) {
    if (!active && !panel.hidden) leave();
    panel.hidden = !active;
    if (!active) return;
    const selected = space.value;
    space.replaceChildren(new Option("Choose a space", ""), ...choices.map(row => {
      const option = new Option(workspaceName(row) + (row.reason ? " · unavailable" : ""), row.space_id);
      option.disabled = !!row.reason;
      return option;
    }));
    space.value = choices.some(row => row.space_id === selected) ? selected : "";
    if (choices.length === 1) space.value = choices[0].space_id;
    if (unresolved) unknown();
    controls();
  }

  function current(attempt) {
    return pending === attempt && !panel.hidden && !document.hidden &&
      session.epoch === attempt.epoch && space.value === attempt.space && session.check(attempt.snapshot);
  }

  async function save(url, body, attempt) {
    try {
      attempt.sent = true;
      const single = space.options.length === 2;
      reference = single ? ` Capture ID ${body.capture_id}.` : ` Space ${attempt.space}, capture ID ${body.capture_id}.`;
      status.textContent = `Saving capture…${reference}`;
      const response = await fetch(url, {method: "POST", cache: "no-store", credentials: "same-origin", redirect: "error",
        headers: admin.headers(),
        body: JSON.stringify(body)});
      if (!current(attempt)) return;
      if (response.status === 401) {
        // The adapter rejected authentication before dispatching to an owner.
        attempt.sent = false;
        await session.unauthorized(attempt.snapshot);
        return;
      }
      const data = await response.json();
      if (!current(attempt)) return;
      if (response.ok && exact(data, ["space_id", "capture_id", "path", "index_state"]) &&
          data.space_id === attempt.space && data.capture_id === body.capture_id &&
          data.path === `Inbox/Captures/${body.capture_id}.md` && ["index_pending", "index_unavailable"].includes(data.index_state)) {
        clearDraft();
        admin.saved(attempt.space);
        status.textContent = `Saved to ${single ? "Inbox" : attempt.space}. ${data.index_state === "index_pending" ?
          "Index update queued." : "Index update unavailable."}`;
      } else if (response.status === 413 && exact(data, ["detail"]) && data.detail === "request_too_large") {
        status.textContent = failures[413].size_limit;
      } else if (response.status === 429 && exact(data, ["detail"]) &&
                 (data.detail === "Rate limit exceeded" || (data.detail === "try_again"))) {
        status.textContent = "Rate limited. Wait before retrying explicitly.";
      } else if (exact(data, ["detail"]) && Object.hasOwn(failures[response.status] || {}, data.detail)) {
        status.textContent = failures[response.status][data.detail];
      } else {
        unresolved = true;
        return unknown();
      }
      admin.reconcilePreferences(response, data.detail);
    } catch {
      if (current(attempt)) {
        unresolved = true;
        unknown();
      }
    } finally {
      if (pending === attempt) {
        pending = null;
        if (!unresolved) reference = "";
        controls();
      }
    }
  }

  clipboard.addEventListener("input", () => { clipboard.value = ""; });
  clipboard.addEventListener("paste", event => {
    event.preventDefault();
    if (clipboard.disabled || panel.hidden || document.hidden || !session.check()) return;
    const snapshot = session.snapshot;
    let clip;
    try { clip = parseClip(event.clipboardData?.getData("text/plain")); }
    catch { /* Invalid clipboard text. */ }
    if (!clip) {
      status.textContent = "Paste a valid Web Clipper clip within the capture size limits.";
      return;
    }
    if ([title, content, source, tags].some(field => field.value) &&
        !window.confirm("Replace the current Quick Capture draft?")) return;
    if (clipboard.disabled || panel.hidden || document.hidden || !session.check(snapshot)) return;
    title.value = clip.title;
    content.value = clip.content;
    source.value = clip.source;
    tags.value = "";
    if (space.options.length !== 2) space.value = "";
    status.textContent = space.value ? "Clip imported. Review it before saving." :
      "Clip imported. Review it and choose a Knowledge Space before saving.";
    (space.value ? title : space).focus();
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (fields.disabled || panel.hidden || document.hidden || !session.check()) return;
    const body = {space_id: space.value, title: title.value.trim(), content: content.value};
    if (source.value.trim()) body.source = source.value.trim();
    if (tags.value.trim()) body.tags = tags.value.split(",").map(tag => tag.trim()).filter(Boolean);
    if (!spaceId(body.space_id) || !body.title || (!body.content.trim() && !body.source)) {
      status.textContent = "Choose a space and enter a title, then provide content or a source URL.";
      return;
    }
    const url = new URL("ui/account/api/capture", base);
    if (url.origin !== location.origin) return;
    body.capture_id = crypto.randomUUID();
    const attempt = pending = {epoch: session.epoch, snapshot: session.snapshot, space: body.space_id, sent: false};
    controls();
    // Order dispatch with the existing cookie mutations without holding the
    // lock for a write response or implying logout can revoke an accepted write.
    await session.locked(() => {
      if (current(attempt)) void save(url, body, attempt);
    });
    if (pending === attempt && !attempt.sent) leave();
  });
  checked.addEventListener("click", () => {
    if (!session.check() || panel.hidden || !unresolved) return;
    unresolved = false;
    reference = "";
    clearDraft();
    status.textContent = "";
    controls();
    space.focus();
  });
  return {show, reset};
}
