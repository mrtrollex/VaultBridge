export function setTheme(dark) {
  document.documentElement.classList.toggle("dark", dark);
  try {
    localStorage.setItem("vaultbridge.theme", dark ? "dark" : "light");
  } catch { /* The preference remains local to this page. */ }
}

let dark = matchMedia("(prefers-color-scheme: dark)").matches;
try {
  const saved = localStorage.getItem("vaultbridge.theme");
  if (saved) dark = saved === "dark";
} catch { /* Use the system preference. */ }
document.documentElement.classList.toggle("dark", dark);
