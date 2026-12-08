const videoId = /^[A-Za-z0-9_-]{11}$/;
const maxContent = 65_536;
const encoder = new TextEncoder();
const fits = (value, limit) => value.length <= limit && encoder.encode(value).length <= limit;

function fitsImportedContent(content) {
  if (!content.trim()) return fits(content, maxContent);
  // Match Quick Capture's literal Markdown wrapper: two fences and three line feeds.
  let fenceLength = 3;
  for (const [run] of content.matchAll(/~+/g)) fenceLength = Math.max(fenceLength, run.length + 1);
  return fits(content, maxContent - (2 * fenceLength + 3));
}

function youtubeVideo(url) {
  if (url.protocol !== "https:" || url.port) return null;
  const watch = ["www.youtube.com", "youtube.com"].includes(url.hostname) && url.pathname === "/watch";
  const ids = watch ? url.searchParams.getAll("v") : [];
  const id = watch && ids.length === 1 ? ids[0] :
    url.hostname === "youtu.be" ? url.pathname.slice(1).replace(/\/$/, "") : "";
  if (!videoId.test(id)) return null;

  const times = [...url.searchParams.getAll("t"), ...new URLSearchParams(url.hash.slice(1)).getAll("t")];
  return {watch, id, time: times.length === 1 ? timestamp(times[0]) : null};
}

function timestamp(value) {
  // YouTube share links use seconds or hour/minute/second components.
  if (!value || value.length > 24) return null;
  const parts = /^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$/.exec(value);
  const time = /^\d+$/.test(value) ? Number(value) :
    parts ? Number(parts[1] || 0) * 3600 + Number(parts[2] || 0) * 60 + Number(parts[3] || 0) : NaN;
  return Number.isSafeInteger(time) && time >= 0 ? time : null;
}

// Serialized by executeScript into the invoking tab's isolated world.
export function readWatchPage(href, id) {
  if (location.href !== href) return null;
  const canonical = document.querySelector('link[rel="canonical"]');
  if (!canonical || new URL(canonical.href).searchParams.get("v") !== id) return null;
  const watches = document.querySelectorAll("ytd-watch-flexy[video-id]");
  const watch = watches.length === 1 ? watches[0] : null;
  if (!watch || watch.getAttribute("video-id") !== id) return null;

  const owners = watch.querySelectorAll("ytd-watch-metadata #owner #channel-name a");
  const owner = owners.length === 1 ? owners[0] : null;
  const channelUrl = owner ? new URL(owner.href) : null;
  const channel = channelUrl?.origin === location.origin && /^\/(?:@[^/]+|channel\/UC[\w-]+)$/.test(channelUrl.pathname) ?
    owner.textContent.trim().replace(/\s+/gu, " ") : "";

  const players = watch.querySelectorAll("ytd-player #movie_player");
  const player = players.length === 1 ? players[0] : null;
  const videos = player?.querySelectorAll(".html5-video-container > video.html5-main-video");
  const video = videos?.length === 1 ? videos[0] : null;
  const playable = video && !watch.matches("[is-live], [is-upcoming]") &&
    !player.matches(".ad-showing, .ad-interrupting, .ytp-live") &&
    video.readyState >= 2 && !video.seeking && Number.isFinite(video.duration) &&
    Number.isFinite(video.currentTime) && video.currentTime > 0 && video.currentTime < video.duration;
  return {channel, time: playable ? Math.floor(video.currentTime) : null};
}

export async function captureTab(tab, selection) {
  const href = tab?.url;
  if (!href || !/^https?:\/\//.test(href)) return {error: "Open an HTTP or HTTPS page to capture it."};
  const url = new URL(href);
  if (url.username || url.password || url.port === "0") return {error: "This page URL cannot be used for capture."};
  const title = (tab.title || url.hostname).trim().replace(/[\r\n]+/g, " ") || url.hostname;
  const selected = selection ?? "";
  if (!fits(title, 256) || !fits(url.href, 2048) || !fits(selected, maxContent)) {
    return {error: "This clip exceeds the capture size limits. Try a shorter selection or source URL."};
  }
  const video = youtubeVideo(url);
  let source = url.href;
  let channel = "";
  if (video) {
    const videoUrl = new URL("https://www.youtube.com/watch");
    videoUrl.searchParams.set("v", video.id);
    let time = video.time;
    if (video.watch) {
      try {
        const [injection] = await chrome.scripting.executeScript({
          target: {tabId: tab.id}, func: readWatchPage, args: [href, video.id],
        });
        const metadata = injection?.result;
        if (metadata && (await chrome.tabs.get(tab.id)).url === href) {
          time ??= metadata.time;
          if (fits(metadata.channel, 256)) channel = metadata.channel;
        }
      } catch {
        // Injection can be denied or the tab can navigate. The URL still works.
      }
    }
    if (time !== null) videoUrl.searchParams.set("t", String(time));
    source = videoUrl.href;
  }
  const content = [channel && "YouTube channel: " + channel, selected].filter(Boolean).join("\n\n");
  if (!fitsImportedContent(content)) return {error: "This clip exceeds the capture size limits. Try a shorter selection."};
  return {text: JSON.stringify({version: "vaultbridge-clip/1", title, source, ...(content ? {content} : {})})};
}
