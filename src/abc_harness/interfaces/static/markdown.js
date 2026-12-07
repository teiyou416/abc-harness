// A small Markdown renderer for session.md and report.md: headings, paragraphs, lists, tables, fenced code,
// inline code, bold, italics, links and images. Every character of the source is escaped before any tag is
// added, and a link or image keeps only a relative, same-site or http(s) address, so a report cannot inject
// markup or script into the page.
"use strict";

const Markdown = (() => {
  const escape = (text) =>
    text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");

  // `address` is already escaped. `base` is the folder a relative address is read from.
  function resolve(address, base) {
    if (/^https?:\/\//i.test(address)) return { href: address, external: true };
    if (/^[a-z][a-z0-9+.-]*:/i.test(address) || address.startsWith("//")) return null;
    if (address.startsWith("#")) return null;
    if (address.startsWith("/")) return { href: address, external: false };
    const parts = (base + address).split("/");
    const out = [];
    for (const part of parts) {
      if (part === "..") out.pop();
      else if (part !== ".") out.push(part);
    }
    return { href: out.join("/"), external: false };
  }

  function inline(text, base) {
    const codes = [];
    let html = escape(text).replace(/`([^`]+)`/g, (_, code) => {
      codes.push(`<code>${code}</code>`);
      return `\u0000${codes.length - 1}\u0000`;
    });
    html = html.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (whole, alt, address) => {
      const target = resolve(address, base);
      return target && !target.external ? `<img src="${target.href}" alt="${alt}">` : alt;
    });
    html = html.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (whole, label, address) => {
      const target = resolve(address, base);
      if (!target) return label;
      const attrs = target.external ? ' target="_blank" rel="noopener noreferrer"' : ' data-link="1"';
      return `<a href="${target.href}"${attrs}>${label}</a>`;
    });
    html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>").replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
    return html.replace(/\u0000(\d+)\u0000/g, (_, i) => codes[Number(i)]);
  }

  const cells = (row) => row.trim().replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim());

  function render(source, base = "") {
    const lines = source.replace(/\r\n/g, "\n").replace(/<!--[\s\S]*?-->/g, "").split("\n");
    const out = [];
    let i = 0;
    while (i < lines.length) {
      const line = lines[i];
      if (/^```/.test(line)) {
        const code = [];
        for (i++; i < lines.length && !/^```/.test(lines[i]); i++) code.push(lines[i]);
        i++;
        out.push(`<pre><code>${escape(code.join("\n"))}</code></pre>`);
      } else if (/^#{1,6}\s/.test(line)) {
        const level = line.match(/^#+/)[0].length;
        out.push(`<h${level}>${inline(line.slice(level).trim(), base)}</h${level}>`);
        i++;
      } else if (/^\s*\|.*\|\s*$/.test(line) && i + 1 < lines.length && /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i + 1])) {
        const head = cells(line).map((cell) => `<th>${inline(cell, base)}</th>`).join("");
        const rows = [];
        for (i += 2; i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i]); i++) {
          rows.push(`<tr>${cells(lines[i]).map((cell) => `<td>${inline(cell, base)}</td>`).join("")}</tr>`);
        }
        out.push(`<table><thead><tr>${head}</tr></thead><tbody>${rows.join("")}</tbody></table>`);
      } else if (/^\s*([-*]|\d+\.)\s/.test(line)) {
        const ordered = /^\s*\d+\./.test(line);
        const items = [];
        for (; i < lines.length && /^\s*([-*]|\d+\.)\s/.test(lines[i]); i++) {
          let item = lines[i].replace(/^\s*([-*]|\d+\.)\s/, "");
          for (; i + 1 < lines.length && /^\s{2,}\S/.test(lines[i + 1]) && !/^\s*([-*]|\d+\.)\s/.test(lines[i + 1]); i++) {
            item += " " + lines[i + 1].trim();
          }
          items.push(`<li>${inline(item, base)}</li>`);
        }
        out.push(ordered ? `<ol>${items.join("")}</ol>` : `<ul>${items.join("")}</ul>`);
      } else if (/^\s*>/.test(line)) {
        const quote = [];
        for (; i < lines.length && /^\s*>/.test(lines[i]); i++) quote.push(lines[i].replace(/^\s*>\s?/, ""));
        out.push(`<blockquote>${inline(quote.join(" "), base)}</blockquote>`);
      } else if (/^\s*(-{3,}|\*{3,})\s*$/.test(line)) {
        out.push("<hr>");
        i++;
      } else if (line.trim() === "") {
        i++;
      } else {
        const paragraph = [];
        for (; i < lines.length && lines[i].trim() !== "" && !/^(```|#{1,6}\s|\s*([-*]|\d+\.)\s|\s*>|\s*\|)/.test(lines[i]); i++) {
          paragraph.push(lines[i].trim());
        }
        if (paragraph.length === 0) paragraph.push(lines[i++].trim());
        out.push(`<p>${inline(paragraph.join(" "), base)}</p>`);
      }
    }
    return out.join("\n");
  }

  return { render, escape };
})();
