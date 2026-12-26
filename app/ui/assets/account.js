import "./theme.js";

const status = document.getElementById("account-status");
const retry = document.getElementById("account-retry");
const username = document.getElementById("account-username");
const phases = Object.fromEntries(["setup", "login", "account"].map(id => [id, document.getElementById(id)]));
const channelName = "vaultbridge.admin-account.v1";
const supported = window.isSecureContext && window.top === window.self &&
  !!navigator.locks?.request && "BroadcastChannel" in window;
const changes = supported ? new BroadcastChannel(channelName) : null;
const csrfFormat = /^[0-9a-f]{64}$/;
let revision = 0;
let snapshot = null;
let expiration;
let submitting = false;

const messages = {
  state_unavailable: "Check storage and setup on the host. If setup already ran, recover the original state and continuity record. Do not initialize again.",
  invalid_credentials: "Check your username and password.",
  invalid_setup_proof: "The setup proof is invalid or expired. Request a new proof on the host.",
  try_again: "Too many attempts. Wait briefly and try again.",
  stale_request: "Account state changed. Review the current form and try again.",
  invalid_username: "Use 1–64 letters, digits, dots, underscores or hyphens, starting with a letter or digit.",
  invalid_password: "Use a password of 15–256 characters for a new password.",
  session_limit: "The active session limit has been reached. Sign out from another browser or recover the account.",
};
const errorMessage = code => messages[code] ?? "The account request could not be completed.";

function hide(message, canRetry = false) {
  revision++;
  snapshot = null;
  clearTimeout(expiration);
  username.textContent = "";
  for (const element of Object.values(phases)) element.hidden = true;
  for (const form of document.querySelectorAll("form")) form.reset();
  status.textContent = message;
  retry.hidden = !canRetry;
}

async function wire(action, data, csrf) {
  const post = data !== undefined;
  const response = await fetch("./api/" + action, {
    method: post ? "POST" : "GET",
    credentials: "same-origin", cache: "no-store", redirect: "error",
    headers: {
      "X-VaultBridge-Account-Request": "1",
      ...(post ? {"Content-Type": "application/json"} : {}),
      ...(csrf ? {"X-VaultBridge-Account-CSRF": csrf} : {}),
    },
    ...(post ? {body: JSON.stringify(data)} : {}),
  });
  const result = await response.json();
  if (!response.ok) throw Error(errorMessage(result.detail));
  return result;
}

async function refresh(message = "") {
  if (!supported || submitting || document.hidden) return;
  hide("Checking account state…");
  const current = revision;
  const started = Date.now();
  try {
    const next = await wire("status");
    if (current !== revision || document.hidden) return;
    if (!Object.hasOwn(phases, next.phase) || (next.phase !== "setup" && !csrfFormat.test(next.csrf))) throw Error();
    if (next.phase === "account") {
      if (location.search === "?open=upgrade") {
        location.replace("./settings?upgrade");
        return;
      }
      if (location.search === "?open=capture" || location.search === "?open=home") {
        location.replace(location.search === "?open=capture" ? "../#quick-capture" : "../");
        return;
      }
      const remaining = next.expires_in * 1000 - (Date.now() - started);
      if (typeof next.username !== "string" || !Number.isFinite(remaining) || remaining <= 0) throw Error();
      username.textContent = next.username;
      expiration = setTimeout(() => hide("Check account to continue.", true), Math.min(remaining, 2147483647));
    }
    snapshot = next;
    phases[next.phase].hidden = false;
    status.textContent = message;
  } catch (error) {
    if (current === revision) hide(error.message || "Could not check account state.", true);
  }
}

async function submit(event) {
  event.preventDefault();
  const action = event.currentTarget.id;
  const expected = action === "logout" || action === "password" ? "account" : action;
  if (submitting || snapshot?.phase !== expected) return;
  const csrf = snapshot.csrf;
  const data = Object.fromEntries(new FormData(event.currentTarget));
  if (action === "login") data.remember = data.remember === "on";
  hide("Working…");
  const captured = revision;
  submitting = true;
  let message = "";
  try {
    await navigator.locks.request(channelName, async () => {
      if (document.hidden || captured !== revision) throw Error(errorMessage("stale_request"));
      changes.postMessage("changing");
      try {
        const response = await wire(action, data, csrf);
        if (response.ok !== true) throw Error();
        if (action === "setup") message = "Administrator created. Sign in to continue.";
        if (action === "password") message = "Password changed. Sign in again.";
        if (action === "logout") message = "Signed out.";
      } finally {
        changes.postMessage("settled");
      }
    });
  } catch (error) {
    message = error.message || "Could not complete the request.";
  } finally {
    for (const name of Object.keys(data)) delete data[name];
    submitting = false;
  }
  await refresh(message);
}

for (const form of document.querySelectorAll("form")) form.addEventListener("submit", submit);
if (supported) {
  retry.addEventListener("click", () => void refresh());
  changes.addEventListener("message", event => {
    if (event.data === "changing") hide("Checking account state…", true);
    if (event.data === "settled") void refresh();
  });
  window.addEventListener("pagehide", () => hide("Checking account state…"));
  window.addEventListener("pageshow", () => void refresh());
  window.addEventListener("focus", () => {
    // Preserve values in a login or setup form while the operator switches apps.
    if (!snapshot || snapshot.phase === "account") void refresh();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && snapshot?.phase === "account") hide("Checking account state…");
    if (!document.hidden && !snapshot) void refresh();
  });
  void refresh();
} else {
  hide("Use a supported browser at the configured HTTPS address.");
}
