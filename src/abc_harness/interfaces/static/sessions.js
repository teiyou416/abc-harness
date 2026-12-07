// The sessions on the left, the workspace on the right, and the reader in the middle.
// The list holds the sessions in runs/; picking one resumes it in the chat, or, when it cannot be resumed (open
// in another harness, or not a chat), opens its session.md to read. The workspace is the file tree of the session
// in view: a file the server serves opens in the reader, and the others are listed but cannot be opened.
"use strict";

(() => {
  const { api, el, notice } = App;
  const $ = (id) => document.getElementById(id);
  let rows = []; // the session list as last read
  let current = null; // the chat's own session folder
  let reading = null; // a session folder opened only to read, or null
  let shownFile = null; // the path open in the reader
  let lastTree = ""; // what the workspace was last built from, so a state change rebuilds it only when needed

  const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
  const root = (folder) => `/api/sessions/${encodeURIComponent(folder)}/`;

  App.sessionTitle = (folder) => (rows.find((row) => row.folder === folder) || {}).title || folder;

  // Sessions are grouped by when they started: today, the last seven days, then by month.
  function group(started) {
    const day = new Date((started || "").slice(0, 10) + "T00:00:00");
    if (Number.isNaN(day.getTime())) return "Earlier";
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const days = Math.round((today - day) / 86400000);
    if (days <= 0) return "Today";
    if (days === 1) return "Yesterday";
    if (days < 7) return "Previous 7 days";
    return day.toLocaleDateString("en", { month: "long", year: "numeric" });
  }

  function item(row) {
    const meta = [(row.started || "").slice(5, 16).replace("T", " "), plural(row.requests, "request")];
    if (!["chat", "unknown"].includes(row.kind)) meta.push(row.kind);
    const classes = [row.folder === current ? "current" : "", row.folder === reading ? "reading" : ""].join(" ").trim();
    return el("li", { class: classes },
      el("button", { type: "button", class: "session", onclick: () => pick(row), "aria-current": row.folder === current ? "true" : false },
        el("span", { class: "title" }, row.title || row.folder),
        el("span", { class: "meta" }, meta.join(", "),
          row.active && row.folder !== current ? el("span", { class: "open" }, "open elsewhere") : null)));
  }

  function draw() {
    const list = $("session-list");
    if (rows.length === 0) {
      list.replaceChildren(el("li", { class: "none" }, "No sessions in runs/ yet. Your first request starts one."));
      return;
    }
    const items = [];
    let heading = null;
    for (const row of rows) {
      const name = group(row.started);
      if (name !== heading) items.push(el("li", { class: "group" }, (heading = name)));
      items.push(item(row));
    }
    list.replaceChildren(...items);
  }

  async function list() {
    try {
      // A session without a request holds nothing to read or continue: only the open one is listed.
      rows = (await api("/api/sessions")).sessions.filter((row) => row.requests > 0 || row.folder === current);
      draw();
      const label = document.querySelector("#session-label strong");
      if (label && current) label.textContent = App.sessionTitle(current);
    } catch (error) {
      notice(error.message, true);
    }
  }

  async function pick(row) {
    if (row.folder === current) {
      reading = null;
      App.show("chat");
      tree(current);
      draw();
      return;
    }
    if (row.resumable && !row.active && App.resume && await App.resume(row.folder)) {
      reading = null;
      return;
    }
    read(row.folder, row.active ? "This session is open in another harness. You can read it here, not continue it."
      : row.resumable ? null : "This session was not a chat, so it cannot be continued. You can read it here.");
  }

  // Open a session only to read it: its session.md in the reader and its files in the workspace.
  async function read(folder, why) {
    reading = folder;
    draw();
    await tree(folder);
    App.show("reader", `${root(folder)}session.md`, why);
  }

  // The workspace

  function build(paths) {
    const top = { dirs: new Map(), files: [] };
    for (const entry of paths) {
      const parts = entry.path.split("/");
      let node = top;
      for (const part of parts.slice(0, -1)) {
        if (!node.dirs.has(part)) node.dirs.set(part, { dirs: new Map(), files: [] });
        node = node.dirs.get(part);
      }
      node.files.push({ name: parts[parts.length - 1], ...entry });
    }
    return top;
  }

  function branch(node, folder, depth) {
    const items = [];
    for (const [name, child] of node.dirs) {
      const closed = depth > 0 && ["record", "plans", "code"].includes(name);
      items.push(el("li", {}, el("details", { open: !closed },
        el("summary", {}, name), branch(child, folder, depth + 1))));
    }
    for (const file of node.files) {
      const href = `${root(folder)}${file.path}`;
      items.push(el("li", {}, file.open
        ? el("button", { type: "button", class: `file${href === shownFile ? " shown" : ""}`, "data-href": href,
          onclick: () => App.show("reader", href) }, file.name)
        : el("span", { class: "file closed", title: "Listed only: the dashboard does not open this file" }, file.name)));
    }
    return el("ul", {}, items);
  }

  async function tree(folder) {
    const target = $("tree");
    $("workspace-folder").textContent = folder || "";
    if (!folder) {
      target.replaceChildren();
      return;
    }
    let session;
    try {
      session = await api(`/api/sessions/${encodeURIComponent(folder)}`);
    } catch {
      target.replaceChildren(el("p", { class: "none" }, "Files appear here once the session has its first request."));
      return;
    }
    const parts = [branch(build(session.tree), folder, 0)];
    if (session.more) parts.push(el("p", { class: "none" }, "More files than the workspace lists."));
    target.replaceChildren(...parts);
  }

  function markShown() {
    for (const button of document.querySelectorAll("#tree .file")) button.classList.toggle("shown", button.dataset.href === shownFile);
  }

  // The reader

  async function showFile(href, why) {
    shownFile = href;
    markShown();
    const relative = decodeURIComponent(href.replace(/^\/api\/sessions\//, ""));
    $("reader-path").textContent = relative.slice(relative.indexOf("/") + 1); // the workspace names the folder
    const body = $("reader-body");
    const parts = why ? [el("p", { class: "banner" }, why)] : [];
    try {
      if (/\.(png|svg)$/i.test(href)) {
        parts.push(el("figure", { class: "figure" }, el("img", { src: href, alt: relative })));
      } else {
        const response = await fetch(href);
        if (response.status === 404 && /\/session\.md$/.test(href)) {
          throw new Error("This session has no session.md yet: it is written when the session's first request ends.");
        }
        if (!response.ok) throw new Error(`${relative}: ${response.status}`);
        const text = await response.text();
        if (/\.md$/i.test(href)) {
          const node = el("div", { class: "markdown" });
          node.innerHTML = Markdown.render(text, href.slice(0, href.lastIndexOf("/") + 1));
          parts.push(node);
        } else {
          parts.push(el("pre", { class: "source" }, text));
        }
      }
      body.replaceChildren(...parts);
      body.scrollTop = 0;
    } catch (error) {
      body.replaceChildren(...parts, el("p", { class: "none" }, error.message));
    }
  }

  // A link in a report: another Markdown file opens in the reader, anything else in a new tab.
  function follow(event) {
    const link = event.target.closest("a[data-link]");
    if (!link) return;
    const href = link.getAttribute("href");
    if (/\.(md|png|svg)$/i.test(href) && href.startsWith("/api/sessions/")) {
      event.preventDefault();
      App.show("reader", href);
    } else {
      link.target = "_blank";
      link.rel = "noopener";
    }
  }

  // The chat's state: follow its session, and read the list and the files again when a task ends.
  let lastKey = "";
  document.addEventListener("chat-state", (event) => {
    const state = event.detail;
    const folder = state.session ? state.session.folder : null;
    const key = `${folder}|${state.session ? state.session.tasks.length : 0}|${state.running}|${state.pending ? 1 : 0}`;
    if (key === lastKey) return;
    const changed = folder !== current;
    lastKey = key;
    current = folder;
    if (changed) reading = null;
    if (!reading && key !== lastTree) {
      lastTree = key;
      tree(current);
    }
    list();
  });

  document.addEventListener("DOMContentLoaded", () => {
    $("sessions-refresh").addEventListener("click", list);
    $("reader-body").addEventListener("click", follow);
    $("log").addEventListener("click", follow);
    list();
  });
  App.view("reader", (href, why) => showFile(href, why));
  App.readSession = read;
  // Leaving the reader for the chat shows the chat's own files again.
  document.addEventListener("DOMContentLoaded", () => {
    for (const back of document.querySelectorAll("#reader-close, .reader-back")) {
      back.addEventListener("click", () => {
        shownFile = null;
        markShown();
        if (reading) {
          reading = null;
          draw();
          lastTree = "";
          tree(current);
        }
      });
    }
  });
})();
