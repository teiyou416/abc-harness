// The Chat view: a request box, the task's live output as the terminal shows it, the agent's questions, plans
// to approve, revise or reject, Stop, a new or resumed session, auto mode, and the model and effort.
"use strict";

(() => {
  const { api, el, notice } = App;
  const $ = (id) => document.getElementById(id);
  let state = null;
  let shownPrompt = null; // the id of the prompt on screen

  function kindOf(text) {
    if (text.startsWith("›")) return "request";
    if (text.startsWith("!") || text.startsWith("\n!")) return "warn";
    if (text.startsWith("✓")) return "ok";
    if (text.startsWith("●")) return "tool";
    if (text.startsWith("Question from the agent") || text.startsWith("Your answer")) return "question";
    return "text";
  }

  function addLine(text) {
    const log = $("log");
    const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
    log.append(el("div", { class: `line ${kindOf(text)}` }, text.replace(/^\n/, "")));
    if (atBottom) log.scrollTop = log.scrollHeight;
  }

  function setStatus(text, spend) {
    $("status").hidden = !text;
    $("status").textContent = text;
    if (spend) $("spend").textContent = spend;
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
    $("session-label").textContent = session ? `Session ${session.id} · ${session.folder} · ${session.tasks.length} requests` : "Starting…";
    const models = $("model");
    models.replaceChildren(...state.models.map((label) => {
      const name = label.split(" (")[0];
      return el("option", { value: name, selected: name === state.model }, label);
    }));
    $("effort").replaceChildren(...state.efforts.map((level) => el("option", { value: level, selected: level === state.effort }, level)));
    $("auto").checked = state.auto;
    $("auto-banner").hidden = !state.auto;
    document.body.classList.toggle("auto-on", state.auto);
    const limits = state.limits;
    $("limits").textContent = `Limits per task: ${limits.time_limit_seconds} s active, ${limits.llm_call_limit} LLM calls, $${limits.cloud_limit_usd} on Modal`;
    $("spend").textContent = state.spend_short;
    $("spend").title = state.spend.join("\n");
    const problem = $("problem");
    const missing = state.missing_keys || [];
    problem.hidden = missing.length === 0 && state.model_ready;
    if (!problem.hidden) {
      const names = missing.length ? missing.join(" and ") : `the key for ${state.model}`;
      problem.replaceChildren(`A request needs ${names}, which ${missing.length > 1 ? "are" : "is"} not set yet. `,
        el("button", { type: "button", class: "link-inline", onclick: () => App.show("keys") }, "Add it on the Keys page."));
    }
    $("send").disabled = state.busy;
    $("stop").hidden = !state.running;
    $("new-session").disabled = state.busy;
    setStatus(state.status);
    showPrompt(state.pending);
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
      if (item.type === "line") addLine(item.text);
      else if (item.type === "status") setStatus(item.text, item.spend);
      else if (item.type === "prompt") { if (state) showPrompt(item.prompt); refresh(); }
      else if (item.type === "state") refresh();
    };
  }

  async function send(event) {
    event.preventDefault();
    const text = $("request").value.trim();
    if (!text) return;
    try {
      await api("/api/request", { text });
      $("request").value = "";
    } catch (error) {
      notice(error.message, true);
    }
    refresh();
  }

  App.resumeButton = (folder) => el("button", {
    type: "button",
    onclick: async (event) => {
      event.stopPropagation();
      try {
        await api("/api/session", { action: "resume", folder });
        App.show("chat");
      } catch (error) {
        notice(error.message, true);
      }
    },
  }, "Resume");

  document.addEventListener("DOMContentLoaded", () => {
    $("request-form").addEventListener("submit", send);
    $("request").addEventListener("keydown", (event) => {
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
      } catch (error) {
        notice(error.message, true);
      }
    });
    $("model").addEventListener("change", (event) => settings({ model: event.target.value }));
    $("effort").addEventListener("change", (event) => settings({ effort: event.target.value }));
    $("auto").addEventListener("change", (event) => settings({ auto: event.target.checked }));
    connect();
  });
  App.view("chat", refresh);
})();
