import { setTheme } from "./theme.js";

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
  folder: "M2 5H9L11 7H22V20H2Z",
  arrow: "M3 12H20M14 6 20 12 14 18",
  date: "M3 5H21V21H3ZM7 3V7M17 3V7M3 10H21",
};
paths.bridge =
  "M1 40 Q80 26 159 40 M1 43 Q80 29 159 43 M37 35V4 M40 35V4 M120 35V4 M123 35V4 M1 39 Q25 31 38 6 Q80 49 122 6 Q135 31 159 39 M16 32V37 M27 22V36 M50 17V34 M60 23V33 M70 27V33 M80 28V33 M90 27V33 M100 23V33 M110 17V34 M133 22V36 M144 32V37";

const groups = {
  Workspace: ["Home", "Notes", "Search", "Inbox"],
  Knowledge: ["Relationships", "Hygiene"],
  Manage: ["Integrations", "Settings"],
};

export function el(tag, text = "", cls = "") {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  return node;
}
export function icon(name) {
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
export function button(text, fn, cls = "") {
  const node = el("button", text, cls);
  node.type = "button";
  node.onclick = fn;
  return node;
}
export function link(text, href) {
  const node = el("a", text);
  node.href = href;
  return node;
}

export function dashboardPage() {
  return [...groups.Workspace, ...groups.Knowledge].find(name => location.hash === "#" + name.toLowerCase());
}

export function setupNavigation({current, onNavigate, onCapture}) {
  const rail = document.querySelector("aside");
  const header = document.querySelector("header");
  const drawer = document.querySelector("#drawer");
  const brand = el("div", "", "brand");
  const logo = el("img");
  logo.src = new URL("./vaultbridge-logo.webp", import.meta.url);
  logo.alt = "";
  const close = button("×", () => drawer.close(), "mobile");
  close.setAttribute("aria-label", "Close navigation");
  brand.append(logo, "VaultBridge", close);
  header.querySelector('[data-action="menu"]').onclick = () => {
    drawer.append(rail);
    drawer.showModal();
  };
  drawer.onclose = () => document.body.prepend(rail);

  const capture = onCapture ?? (() => location.assign("../#quick-capture"));
  const desktop = button("Quick Capture", capture, "primary");
  const mobile = button("Quick Capture", capture, "mobile primary");
  for (const control of [desktop, mobile]) {
    control.dataset.action = "capture";
    control.prepend(icon("plus"));
  }
  if (onCapture) desktop.append(el("kbd", "C"));
  header.append(mobile);

  const nav = el("nav");
  nav.setAttribute("aria-label", "Main");
  for (const [group, names] of Object.entries(groups)) {
    nav.append(el("div", group, "group"));
    for (const name of names) {
      const slug = name.toLowerCase();
      let item;
      if (group === "Manage") item = link(name, (onNavigate ? "./account/" : "./") + slug);
      else if (onNavigate) item = button(name, () => onNavigate(name));
      else item = link(name, name === "Home" ? "../" : "../#" + slug);
      item.prepend(icon(name));
      nav.append(item);
    }
  }

  function themeLabel() {
    const dark = document.documentElement.classList.contains("dark");
    toggle.replaceChildren(icon(dark ? "sun" : "moon"), dark ? "Light theme" : "Dark theme");
  }
  const toggle = button("", () => {
    setTheme(!document.documentElement.classList.contains("dark"));
    themeLabel();
  });
  toggle.id = "theme";
  toggle.dataset.action = "theme";
  themeLabel();
  rail.append(brand, desktop, nav, el("div", "", "spacer"), toggle);

  const settings = nav.querySelector('a[href$="settings"]');
  return {
    show(canCapture, page = current, workspace = "") {
      desktop.hidden = mobile.hidden = !canCapture;
      if (onNavigate) settings.hash = workspace;
      for (const item of nav.querySelectorAll("a, button")) {
        const active = item.textContent === page;
        item.classList.toggle("on", active);
        if (active) item.setAttribute("aria-current", "page");
        else item.removeAttribute("aria-current");
      }
      document.querySelector("#page").textContent = page;
      header.hidden = rail.hidden = false;
    },
    hide() {
      drawer.close();
      if (onNavigate) settings.hash = "";
      header.hidden = rail.hidden = true;
    },
  };
}
