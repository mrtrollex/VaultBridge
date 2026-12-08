import {captureTab} from "./capture.js";

const preview = chrome.runtime.getURL("preview.html");
const lifetime = 20_000;
let queue = Promise.resolve();

function ordered(operation) {
  const result = queue.then(operation);
  queue = result.catch(() => {});
  return result;
}

async function remove(tabId) {
  const {pending} = await chrome.storage.session.get("pending");
  if (pending?.tabId === tabId) await chrome.storage.session.remove("pending");
}

async function openPreview(tab, selection, error) {
  const clip = error ? {error} : await captureTab(tab, selection);
  await ordered(async () => {
    const {id} = await chrome.tabs.create({url: preview});
    await chrome.storage.session.set({pending: {tabId: id, until: Date.now() + lifetime, ...clip}});
    setTimeout(() => { void ordered(() => remove(id)).catch(() => {}); }, lifetime);
  });
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "clip-selection", title: "Clip selection to VaultBridge", contexts: ["selection"],
    documentUrlPatterns: ["http://*/*", "https://*/*"],
  });
});
chrome.action.onClicked.addListener(tab => {
  void openPreview(tab).catch(() => {});
});
chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId !== "clip-selection") return;
  const usable = !info.editable && !info.frameId && info.selectionText?.trim() &&
    info.pageUrl === tab?.url;
  const error = usable ? null : "Select text on the main page outside editable fields, then try again.";
  void openPreview(tab, info.selectionText, error).catch(() => {});
});
chrome.tabs.onRemoved.addListener(tabId => {
  void ordered(() => remove(tabId)).catch(() => {});
});
chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (message !== "take-clip" || sender.url !== preview || !sender.tab?.id) return false;
  void ordered(async () => {
    const {pending} = await chrome.storage.session.get("pending");
    if (!pending || pending.tabId !== sender.tab.id) return null;
    await chrome.storage.session.remove("pending");
    return pending.until >= Date.now() ? {text: pending.text, error: pending.error} : null;
  }).then(respond, () => respond(null));
  return true;
});
