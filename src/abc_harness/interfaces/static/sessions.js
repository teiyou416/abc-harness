// The Sessions view: the sessions in runs/, and one session's session.md, task reports, figures and run
// statistics. Reading only; resuming a session is part of the chat.
"use strict";

(() => {
  const { api, el, notice } = App;
  let open = null; // the folder shown

  const when = (started) => (started || "").slice(0, 16).replace("T", " ");

  async function list() {
    const target = document.getElementById("session-list");
    try {
      const { sessions } = await api("/api/sessions");
      target.replaceChildren(...sessions.map((row) => el("li", { class: row.folder === open ? "current" : "" },
        el("button", { type: "button", class: "link", onclick: () => read(row.folder) },
          el("span", { class: "title" }, row.title || row.folder),
          el("span", { class: "muted" }, `${when(row.started)} · ${row.kind} · ${row.requests} requests, ${row.kept_tasks} kept`,
            row.active ? " · open" : "")),
        App.resumeButton && row.resumable ? App.resumeButton(row.folder) : null)));
      if (sessions.length === 0) target.replaceChildren(el("li", { class: "muted" }, "No sessions in runs/ yet."));
    } catch (error) {
      notice(error.message, true);
    }
  }

  async function markdown(path, base) {
    const response = await fetch(path);
    if (!response.ok) throw new Error(`${path}: ${response.status}`);
    const node = el("div", { class: "markdown" });
    node.innerHTML = Markdown.render(await response.text(), base);
    node.addEventListener("click", (event) => {
      const link = event.target.closest("a[data-link]");
      if (!link) return;
      const href = link.getAttribute("href");
      if (/\.md$/.test(href)) {
        event.preventDefault();
        showFile(href);
      } else {
        link.target = "_blank";
      }
    });
    return node;
  }

  async function showFile(path, scroll = true) {
    const body = document.getElementById("file-body");
    const base = path.slice(0, path.lastIndexOf("/") + 1);
    try {
      body.replaceChildren(el("p", { class: "path" }, path.replace(/^\/api\/sessions\//, "")), await markdown(path, base));
      if (scroll) body.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      notice(error.message, true);
    }
  }

  async function read(folder) {
    open = folder;
    const view = document.getElementById("session-view");
    const root = `/api/sessions/${encodeURIComponent(folder)}/`;
    try {
      const session = await api(`/api/sessions/${encodeURIComponent(folder)}`);
      const tasks = session.tasks.map((task) => {
        const files = session.files.filter((f) => f.startsWith(`${task.folder}/`));
        const figures = files.filter((f) => /\/figures\/[^/]+\.png$/.test(f));
        const records = files.filter((f) => /\/record\//.test(f));
        return el("details", { class: "task" },
          el("summary", {}, task.folder),
          el("div", { class: "buttons" },
            files.includes(`${task.folder}/report.md`)
              ? el("button", { type: "button", onclick: () => showFile(`${root}${task.folder}/report.md`) }, "Report") : null),
          el("pre", { class: "summary" }, task.summary.join("\n").trim()),
          figures.length ? el("div", { class: "figures" }, figures.map((f) =>
            el("a", { href: `${root}${f}`, target: "_blank", rel: "noopener" }, el("img", { src: `${root}${f}`, alt: f })))) : null,
          records.length ? el("ul", { class: "records" }, records.map((f) =>
            el("li", {}, el("a", { href: `${root}${f}`, target: "_blank", rel: "noopener" }, f.slice(task.folder.length + 1))))) : null);
      });
      const parts = [el("h2", {}, folder)];
      if (App.resumeButton) parts.push(App.resumeButton(folder));
      parts.push(tasks.length ? el("div", { class: "tasks" }, tasks) : el("p", { class: "muted" }, "No kept tasks in this session."));
      parts.push(el("div", { id: "file-body" }));
      view.replaceChildren(...parts);
      if (session.files.includes("session.md")) await showFile(`${root}session.md`, false);
      list();
    } catch (error) {
      notice(error.message, true);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("sessions-refresh").addEventListener("click", list);
  });
  App.view("sessions", list);
  App.readSession = read;
})();
