// The @ menu of the request box: type @ to pick a paper from the local library. The box shows the paper as
// @"Title"; Send puts its library path in its place (`papers/FC/Draft.pdf`), the same text the terminal's @ menu
// inserts, so the agent finds it in its list of library papers.
"use strict";

(() => {
  const { api, el } = App;
  const MENU_ROWS = 50;
  const FRESH_MS = 10000; // the library listing is read again after this, so a paper saved meanwhile shows up
  // An @ that starts a mention: not inside a word or an e-mail address, as in the terminal.
  const MENTION = /(?<![A-Za-z0-9_.+@-])@([^@`"\n]*)$/;
  const picked = new Map(); // what the box shows, @"Title", to the label Send puts there
  let listing = null;
  let listedAt = 0;
  let matches = [];
  let active = 0;
  let box = null;
  let menu = null;

  async function papers() {
    if (!listing || Date.now() - listedAt > FRESH_MS) {
      try {
        listing = (await api("/api/papers")).papers;
      } catch {
        listing = [];
      }
      listedAt = Date.now();
    }
    return listing;
  }

  function mention() {
    if (box.selectionStart !== box.selectionEnd) return null;
    const before = box.value.slice(0, box.selectionStart);
    const hit = before.match(MENTION);
    return hit ? { start: before.length - hit[0].length, query: hit[1].toLowerCase() } : null;
  }

  function close() {
    matches = [];
    menu.hidden = true;
    box.removeAttribute("aria-activedescendant");
    box.setAttribute("aria-expanded", "false");
  }

  function draw() {
    menu.replaceChildren(...matches.map((paper, i) => el("li", {
      id: `paper-${i}`, role: "option", class: i === active ? "active" : "", "aria-selected": String(i === active),
      onmousedown: (event) => { event.preventDefault(); choose(i); },
    }, el("span", { class: "paper-title" }, paper.title), el("span", { class: "paper-path" }, paper.label))));
    menu.hidden = false;
    box.setAttribute("aria-expanded", "true");
    box.setAttribute("aria-activedescendant", `paper-${active}`);
    menu.children[active]?.scrollIntoView({ block: "nearest" });
  }

  async function update() {
    const found = mention();
    if (!found) return close();
    const all = await papers();
    if (mention()?.query !== found.query) return; // the box changed while the listing loaded
    matches = all.filter((p) => p.label.toLowerCase().includes(found.query) || p.title.toLowerCase().includes(found.query))
      .slice(0, MENU_ROWS);
    active = 0;
    if (matches.length) draw();
    else close();
  }

  // Two papers with one title get the file name too, so each shown name stands for one paper.
  function shownName(paper) {
    for (const name of [`@"${paper.title}"`, `@"${paper.title} (${paper.label.split("/").pop()})"`, `@"${paper.label}"`]) {
      if (!picked.has(name) || picked.get(name) === paper.label) return name;
    }
    return `@"${paper.label}"`;
  }

  function choose(i) {
    const found = mention();
    const paper = matches[i];
    if (!found || !paper) return close();
    const name = shownName(paper);
    picked.set(name, paper.label);
    const end = box.selectionStart;
    box.setRangeText(`${name} `, found.start, end, "end");
    close();
    box.focus();
  }

  // Called by the request box first: true when the key belonged to the open menu.
  function key(event) {
    if (menu.hidden || !matches.length || event.isComposing) return false;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      active = (active + (event.key === "ArrowDown" ? 1 : matches.length - 1)) % matches.length;
      draw();
    } else if (event.key === "Enter" || event.key === "Tab") {
      choose(active);
    } else if (event.key === "Escape") {
      close();
    } else {
      return false;
    }
    event.preventDefault();
    return true;
  }

  // The request as sent: each picked paper's shown name replaced by its library path.
  function expand(text) {
    let out = text;
    for (const [name, label] of picked) out = out.split(name).join(`\`${label}\``);
    return out;
  }

  App.papers = { key, expand, clear: () => picked.clear() };

  document.addEventListener("DOMContentLoaded", () => {
    box = document.getElementById("request");
    menu = el("ul", { id: "paper-menu", role: "listbox", "aria-label": "Papers in the local library", hidden: true });
    box.before(menu);
    box.setAttribute("aria-controls", "paper-menu");
    box.setAttribute("aria-autocomplete", "list");
    box.addEventListener("input", update);
    box.addEventListener("click", update);
    box.addEventListener("blur", close);
  });
})();
