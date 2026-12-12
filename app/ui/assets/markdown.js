// Deliberately small Markdown subset. Unrecognized syntax remains plain text.
function element(tag, text = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function localTarget(path, href) {
  let target;
  try {
    target = decodeURIComponent(href.split("#")[0]);
  } catch {
    return null;
  }
  if (!target || /[:\\?%#\x00-\x1f\x7f]/.test(target) || target.startsWith("/")) return null;
  const parts = path.split("/").slice(0, -1);
  for (const piece of target.split("/")) {
    if (piece === ".") continue;
    if (piece === "..") {
      if (!parts.length) return null;
      parts.pop();
    } else if (piece) parts.push(piece);
    else return null;
  }
  return /\.md$/i.test(parts.at(-1) || "") ? parts.join("/") : null;
}

function externalTarget(value) {
  if (!/^https?:\/\//i.test(value) || /[\s\\\x00-\x1f\x7f]/.test(value)) return null;
  try {
    const url = new URL(value);
    if (!url.username && !url.password && url.hostname) return url.href;
  } catch {
    /* Render the original text. */
  }
  return null;
}

export function markdown(content, path, links, open) {
  const output = document.createDocumentFragment();
  const resolved = new Map(
    links.filter((link) => link.resolved_path).map((link) => [link.target, link.resolved_path]),
  );
  const lines = content.replace(/\r\n?/g, "\n").split("\n");
  // Bound DOM growth even for punctuation-heavy notes.
  let budget = 6000;
  function inline(parent, text) {
    const syntax =
      /!?\[\[([^\]\n]{1,1024})\]\]|!?\[([^\]\n]{1,512})\]\(([^)\n]{1,2048})\)|\x60([^\x60]{1,1024})\x60|\*\*([^*]{1,1024})\*\*/g;
    let end = 0;
    for (const match of text.matchAll(syntax)) {
      if (--budget < 0) break;
      parent.append(text.slice(end, match.index));
      const [raw, wiki, label, href, code, bold] = match;
      end = match.index + raw.length;
      if (code || bold) {
        parent.append(element(code ? "code" : "strong", code || bold));
        continue;
      }
      const [name, alias] = (wiki || "").split("|");
      const target = wiki ? resolved.get(name.split("#")[0]) : localTarget(path, href);
      const url = href && externalTarget(href);
      if (raw.startsWith("!") || (!target && !url)) parent.append(raw);
      else if (url) {
        const a = element("a", label);
        a.href = url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        parent.append(a);
      } else {
        const button = element("button", alias || name || label);
        button.className = "text";
        button.onclick = () => open(target);
        parent.append(button);
      }
    }
    parent.append(text.slice(end));
  }
  function cells(line) {
    return line
      .trim()
      .replace(/^\||\|$/g, "")
      .split("|")
      .map((cell) => cell.trim());
  }
  let list;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (--budget < 0) {
      output.append(element("pre", lines.slice(i).join("\n")));
      break;
    }
    const bullet = line.match(/^\s{0,3}([-+*]|\d+\.)\s+(.+)/);
    if (bullet) {
      const tag = bullet[1].endsWith(".") ? "ol" : "ul";
      if (list?.localName !== tag) {
        list = element(tag);
        output.append(list);
      }
      const item = element("li");
      inline(item, bullet[2]);
      list.append(item);
      continue;
    }
    list = null;
    if (!line.trim()) continue;
    const fence = line.match(/^ {0,3}(\x60{3,}|~{3,})/);
    const heading = line.match(/^(#{1,6})\s+(.+)/);
    if (fence) {
      const start = ++i;
      while (i < lines.length && !lines[i].trim().startsWith(fence[1])) i++;
      const pre = element("pre");
      pre.append(element("code", lines.slice(start, i).join("\n")));
      output.append(pre);
    } else if (
      line.includes("|") &&
      lines[i + 1]?.includes("|") &&
      cells(lines[i + 1]).every((cell) => /^:?-{3,}:?$/.test(cell))
    ) {
      const table = element("table");
      const start = i;
      do {
        const row = table.insertRow();
        for (const text of cells(lines[i])) {
          if (--budget < 0) return element("pre", content);
          const cell = element(i === start ? "th" : "td");
          inline(cell, text);
          row.append(cell);
        }
        if (i === start) i++;
      } while (lines[i + 1]?.includes("|") && ++i);
      output.append(table);
    } else {
      const quote = /^> ?/.test(line);
      const block = element(heading ? "h" + heading[1].length : quote ? "blockquote" : "p");
      inline(block, heading ? heading[2] : line.replace(/^> ?/, ""));
      output.append(block);
    }
  }
  return output;
}
