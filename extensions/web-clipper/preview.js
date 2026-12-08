const element = id => document.getElementById(id);
const status = element("status");
const dashboard = element("dashboard");
const settings = element("settings");
const settingsStatus = element("settings-status");
const link = element("open-dashboard");
const copy = element("copy");
const fallback = element("copy-text");

function dashboardUrl(value) {
  if (typeof value !== "string" || value.length > 2048 || !/^https:\/\//.test(value)) return null;
  const url = URL.parse(value);
  if (!url || url.username || url.password || url.search || url.hash || url.port === "0" ||
      !/\/ui\/?$/.test(url.pathname)) return null;
  if (!url.pathname.endsWith("/")) url.pathname += "/";
  return url.href;
}

function showShortcut(url) {
  dashboard.value = url ?? "";
  link.hidden = !url;
  if (url) link.href = url + "#quick-capture";
  else link.removeAttribute("href");
  settings.open = !url;
}

settings.querySelector("form").addEventListener("submit", async event => {
  event.preventDefault();
  const url = dashboardUrl(dashboard.value.trim());
  if (!url) {
    settingsStatus.textContent = "Enter the trusted HTTPS Dashboard URL ending in /ui/.";
    return;
  }
  try {
    await chrome.storage.local.set({dashboardUrl: url});
    showShortcut(url);
    settingsStatus.textContent = "";
  } catch {
    settingsStatus.textContent = "Could not save the Dashboard shortcut.";
  }
});

async function loadShortcut() {
  try {
    const saved = await chrome.storage.local.get("dashboardUrl");
    showShortcut(dashboardUrl(saved.dashboardUrl));
  } catch {
    settingsStatus.textContent = "Could not load the Dashboard shortcut.";
  }
}

async function loadClip() {
  let clip;
  try { clip = await chrome.runtime.sendMessage("take-clip"); }
  catch { /* The preview can be reloaded after the draft has been consumed. */ }
  if (!clip?.text) {
    status.textContent = clip?.error || "No clip available. Capture the page again.";
    return;
  }
  const data = JSON.parse(clip.text);
  element("title").textContent = data.title;
  element("source").textContent = data.source;
  element("content").textContent = data.content || "";
  element("content").hidden = !data.content;
  element("clip").hidden = false;
  status.textContent = "";
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(clip.text);
      fallback.hidden = true;
      fallback.value = "";
      status.textContent = "Clip copied. Paste it into Quick Capture.";
    } catch {
      fallback.hidden = false;
      fallback.value = clip.text;
      fallback.select();
      status.textContent = "Copy the selected clip text using your browser's Copy command.";
    }
  });
}

void loadShortcut();
void loadClip();
