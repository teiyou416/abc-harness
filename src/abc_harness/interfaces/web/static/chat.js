// The Chat view: a request box with the model, effort and auto mode in it, the task's live output as the terminal
// shows it, the agent's questions, plans to approve, revise or reject, Stop, and three rings above the box for what
// a task has left of its limits. A resumed session shows its earlier requests and answers from session.md first.
"use strict";

(() => {
  const { api, el, notice } = App;
  const $ = (id) => document.getElementById(id);
  let state = null;
  let shownPrompt = null; // the id of the prompt on screen
  let opened = 0; // counts the session marks seen, so an earlier session's history never lands in a later one

  function kindOf(text) {
    if (text.startsWith("›")) return "request";
    if (text.startsWith("!") || text.startsWith("\n!")) return "warn";
    if (text.startsWith("✓")) return "ok";
    if (text.startsWith("●")) return "tool";
    if (text.startsWith("Question from the agent") || text.startsWith("Your answer")) return "question";
    return "text";
  }

  // `given` is the kind the server sent, if any: the agent's final reply ("answer") is Markdown and is rendered.
  function addLine(text, given) {
    const log = $("log");
    const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
    if (given === "answer") {
      const body = el("div", { class: "markdown answer" });
      body.innerHTML = Markdown.render(text);
      log.append(body);
    } else {
      const kind = kindOf(text);
      const shown = text.replace(/^\n/, "");
      log.append(el("div", { class: `line ${kind}` }, kind === "request" ? shown.replace(/^›\s*/, "") : shown));
    }
    if (atBottom) log.scrollTop = log.scrollHeight;
  }

  function setStatus(text, spend, usage) {
    $("status").hidden = !text;
    $("status").textContent = text;
    if (spend) $("spend").textContent = spend;
    if (state && usage !== undefined) rings(state.limits, usage);
  }

  // A session was opened (at start, new, or resumed): the log shows only what follows, after the earlier
  // requests of a resumed session.
  function sessionOpened(item) {
    const mark = ++opened;
    $("log").replaceChildren();
    if (item.resumed > 0) earlier(item.folder, mark);
  }

  async function earlier(folder, mark) {
    const root = `/api/sessions/${encodeURIComponent(folder)}/`;
    let text;
    try {
      const response = await fetch(`${root}session.md`);
      if (!response.ok) return;
      text = await response.text();
    } catch {
      return;
    }
    if (mark !== opened) return;
    const parts = [];
    for (const entry of text.split(/^## \d+\. /m).slice(1)) {
      const question = (entry.match(/\*\*Question\*\*\n\n([\s\S]*?)\n\n\*\*Answer\*\*/) || [])[1] || entry.split("\n")[0];
      const answer = ((entry.match(/\*\*Answer\*\*\n\n([\s\S]*)$/) || [])[1] || "").trim();
      const outcome = (entry.match(/Outcome: (.*)/) || [])[1] || "";
      parts.push(el("div", { class: "line request" }, question.trim()));
      if (answer && answer !== "(no answer)") {
        const body = el("div", { class: "markdown answer" });
        body.innerHTML = Markdown.render(answer, root);
        parts.push(body);
      }
      if (outcome) {
        const line = el("div", { class: "line outcome" });
        line.innerHTML = Markdown.render(outcome, root).replace(/^<p>|<\/p>\s*$/g, "");
        parts.push(line);
      }
    }
    if (!parts.length) return;
    parts.push(el("div", { class: "resumed" }, "Resumed here"));
    $("log").prepend(...parts);
    $("log").scrollTop = $("log").scrollHeight;
  }

  function duration(seconds) {
    const minutes = Math.max(0, Math.round(seconds / 60));
    if (minutes < 60) return `${minutes} min`;
    return minutes % 60 ? `${Math.floor(minutes / 60)} h ${minutes % 60} min` : `${minutes / 60} h`;
  }

  // One ring per limit, full while no task runs, emptying as the running task uses it.
  function rings(limits, usage) {
    const used = usage || { active_seconds: 0, llm_calls: 0, cloud_usd: 0 };
    const money = (usd) => `$${usd < 10 ? usd.toFixed(2).replace(/\.00$/, "") : Math.round(usd)}`;
    const rows = [
      ["Time", limits.time_limit_seconds, used.active_seconds, duration, "of active time"],
      ["Calls", limits.llm_call_limit, used.llm_calls, (n) => String(Math.max(0, Math.round(n))), "model calls"],
      ["Modal", limits.cloud_limit_usd, used.cloud_usd, money, "of Modal spend"],
    ];
    $("limits").classList.toggle("running", Boolean(usage));
    $("limits").replaceChildren(...rows.map(([name, limit, spent, show, what]) => {
      const left = limit > 0 ? Math.min(1, Math.max(0, 1 - spent / limit)) : 0;
      const ring = el("span", { class: `ring${left < 0.2 ? " low" : ""}`, "aria-hidden": "true" });
      ring.style.setProperty("--left", left.toFixed(3));
      const title = usage ? `${show(limit - spent)} left: ${show(spent)} used of ${show(limit)} ${what}`
        : `Each task gets ${show(limit)} ${what}`;
      return el("span", { class: "limit", title },
        ring, el("span", { class: "limit-text" }, el("strong", {}, show(usage ? limit - spent : limit)), el("span", {}, name)),
        el("span", { class: "visually-hidden" }, title));
    }));
  }

  function colorPlan(text) {
    return text.split("\n").map((line) => {
      const kind = /^\+(?!\+\+)/.test(line) ? "add" : /^-(?!--)/.test(line) ? "del" : /^@@/.test(line) ? "hunk" : "";
      return kind ? el("span", { class: kind }, line + "\n") : line + "\n";
    });
  }

  async function answer(body) {
    try {
      await api("/api/answer", { id: shownPrompt, ...body });
    } catch (error) {
      notice(error.message, true);
    }
  }

  function showPrompt(prompt) {
    const box = $("prompt");
    if (!prompt) {
      box.hidden = true;
      shownPrompt = null;
      return;
    }
    if (prompt.id === shownPrompt) return;
    shownPrompt = prompt.id;
    const text = $("prompt-text");
    text.value = "";
    if (prompt.kind === "question") {
      $("prompt-body").replaceChildren(el("h3", {}, "Question from the agent"), el("p", { class: "question" }, prompt.question));
      text.placeholder = "Your answer";
      $("prompt-buttons").replaceChildren(
        el("button", { type: "button", class: "primary", onclick: () => answer({ answer: text.value }) }, "Answer"));
    } else {
      $("prompt-body").replaceChildren(el("h3", {}, "Approve this plan?"), el("pre", { class: "plan" }, colorPlan(prompt.plan)));
      text.placeholder = "Comment: what should change (needed to revise; optional to reject)";
      $("prompt-buttons").replaceChildren(
        el("button", { type: "button", class: "primary", onclick: () => answer({ decision: "approve" }) }, "Approve"),
        el("button", { type: "button", onclick: () => answer({ decision: "revise", comment: text.value }) }, "Revise"),
        el("button", { type: "button", class: "danger", onclick: () => answer({ decision: "reject", comment: text.value }) }, "Reject"));
    }
    box.hidden = false;
    text.focus();
  }

  function render(next) {
    state = next;
    const session = state.session;
    const count = session ? session.tasks.length : 0;
    $("session-label").replaceChildren(...(session
      ? [el("strong", {}, App.sessionTitle ? App.sessionTitle(session.folder) : session.folder),
         el("span", { class: "muted" }, `${count} ${count === 1 ? "request" : "requests"}`)]
      : ["Starting…"]));
    const models = $("model");
    models.replaceChildren(...state.models.map((label) => {
      const name = label.split(" (")[0];
      return el("option", { value: name, selected: name === state.model }, label);
    }));
    $("effort").replaceChildren(...state.efforts.map((level) => el("option", { value: level, selected: level === state.effort }, level)));
    $("auto").checked = state.auto;
    $("developer").checked = state.developer;
    $("auto-banner").hidden = !state.auto;
    document.body.classList.toggle("auto-on", state.auto);
    rings(state.limits, state.usage);
    $("spend").textContent = state.spend_short;
    $("spend").title = state.spend.join("\n");
    const problem = $("problem");
    const missing = state.missing_keys || [];
    problem.hidden = missing.length === 0 && state.model_ready;
    if (!problem.hidden) {
      const names = missing.length ? missing.join(" and ") : `the key for ${state.model}`;
      problem.replaceChildren(`A request needs ${names}, which ${missing.length > 1 ? "are" : "is"} not set yet. `,
        el("button", { type: "button", class: "link-inline", onclick: () => App.show("manage", "keys") }, "Add it under Manage, API keys."));
    }
    $("send").disabled = state.busy;
    $("stop").hidden = !state.running;
    $("new-session").disabled = state.busy;
    setStatus(state.status);
    showPrompt(state.pending);
    document.dispatchEvent(new CustomEvent("chat-state", { detail: state }));
  }

  async function refresh() {
    try {
      render(await api("/api/state"));
    } catch (error) {
      notice(error.message, true);
    }
  }

  async function settings(body) {
    try {
      await api("/api/settings", body);
    } catch (error) {
      notice(error.message, true);
    }
    refresh();
  }

  function connect() {
    const events = new EventSource("/api/events");
    events.onmessage = (message) => {
      const item = JSON.parse(message.data);
      if (item.type === "line") addLine(item.text, item.kind);
      else if (item.type === "session") sessionOpened(item);
      else if (item.type === "status") setStatus(item.text, item.spend, item.usage);
      else if (item.type === "prompt") { if (state) showPrompt(item.prompt); refresh(); }
      else if (item.type === "state") refresh();
    };
  }

  async function send(event) {
    event.preventDefault();
    const text = App.papers.expand($("request").value.trim());
    if (!text) return;
    try {
      await api("/api/request", { text });
      $("request").value = "";
      App.papers.clear();
    } catch (error) {
      notice(error.message, true);
    }
    refresh();
  }

  // Open a session from the list: resume it here, and say why when it cannot be resumed.
  App.resume = async (folder) => {
    if (state && state.session && state.session.folder === folder) {
      App.show("chat");
      return true;
    }
    try {
      await api("/api/session", { action: "resume", folder });
      App.show("chat");
      return true;
    } catch (error) {
      notice(error.message, true);
      return false;
    }
  };

  document.addEventListener("DOMContentLoaded", () => {
    $("request-form").addEventListener("submit", send);
    $("request").addEventListener("keydown", (event) => {
      if (App.papers.key(event)) return;
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) send(event);
    });
    $("stop").addEventListener("click", async () => {
      try {
        await api("/api/stop", {});
      } catch (error) {
        notice(error.message, true);
      }
    });
    $("new-session").addEventListener("click", async () => {
      try {
        await api("/api/session", { action: "new" });
        App.show("chat");
        $("request").focus();
      } catch (error) {
        notice(error.message, true);
      }
    });
    $("model").addEventListener("change", (event) => settings({ model: event.target.value }));
    $("effort").addEventListener("change", (event) => settings({ effort: event.target.value }));
    $("auto").addEventListener("change", (event) => settings({ auto: event.target.checked }));
    $("developer").addEventListener("change", (event) => settings({ developer: event.target.checked }));
    connect();
    setInterval(() => { if (state && state.running && !document.hidden) refresh(); }, 5000);
  });
  App.view("chat", refresh);
})();
