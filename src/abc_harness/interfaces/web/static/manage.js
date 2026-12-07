// The Manage view: four tabs. Settings saves the defaults every new chat, ask and dashboard start with to .env;
// API keys (keys.js) saves the keys; Prompts edits the researcher's own copy of SOUL.md and rules.md in
// prompts/ in ABC_HOME; Skills creates, edits and deletes skills/<name>/SKILL.md. Each tab reads the server again
// when it opens, so a change made elsewhere shows.
"use strict";

const Manage = (() => {
  const { api, el, notice } = App;
  const $ = (id) => document.getElementById(id);
  const tabs = {};
  let current = "settings";

  // A tab registers the function that fills it when it opens.
  function tab(name, open) {
    tabs[name] = open;
  }

  function select(name) {
    if (name !== current && !leave()) return;
    current = name;
    for (const button of document.querySelectorAll("#manage [role=tab]")) {
      const on = button.id === `tab-${name}`;
      button.setAttribute("aria-selected", String(on));
      button.tabIndex = on ? 0 : -1;
      $(button.getAttribute("aria-controls")).hidden = !on;
    }
    tabs[name]?.();
  }

  function envFile(path) {
    for (const node of document.querySelectorAll(".env-file")) node.textContent = path;
  }

  // An editor with unsaved text asks before it is left. `dirty` returns true while the text differs from the saved.
  const editors = [];
  function leave() {
    return !editors.some((dirty) => dirty()) || confirm("Leave without saving your changes?");
  }

  // Settings

  let defaults = null;

  function efforts(model, chosen) {
    const list = defaults.efforts[model] || [];
    $("default-effort").replaceChildren(...list.map((e) => el("option", { value: e, selected: e === chosen }, e)));
  }

  function renderSettings(data) {
    defaults = data;
    envFile(data.env_file);
    $("default-auto").checked = data.auto;
    $("default-developer").checked = data.developer;
    $("default-model").replaceChildren(...Object.keys(data.efforts).map((name) =>
      el("option", { value: name, selected: name === data.model }, name)));
    efforts(data.model, data.effort);
    $("auto-warning").hidden = !data.auto;
  }

  async function openSettings() {
    try {
      renderSettings(await api("/api/defaults"));
    } catch (error) {
      notice(error.message, true);
    }
  }

  async function saveSettings(event) {
    event.preventDefault();
    const body = { auto: $("default-auto").checked, developer: $("default-developer").checked,
      model: $("default-model").value, effort: $("default-effort").value };
    if (body.auto && !defaults.auto &&
        !confirm("Save auto mode? Every new chat and ask will approve its plans without asking you.")) return;
    try {
      const data = await api("/api/defaults", body);
      renderSettings(data);
      notice(data.note || "Saved. New chats start with these settings, and this chat uses them now.", Boolean(data.note));
    } catch (error) {
      notice(error.message, true);
    }
  }

  // Prompts

  let prompts = [];
  let promptName = "SOUL.md";
  const promptSaved = () => prompts.find((p) => p.name === promptName);

  function renderPrompts(data, keepText = false) {
    prompts = data.prompts;
    $("prompt-dir").textContent = data.dir;
    $("prompt-pick").replaceChildren(...prompts.map((p) => el("button", {
      type: "button", "aria-pressed": String(p.name === promptName),
      onclick: () => { if (p.name !== promptName && leave()) { promptName = p.name; renderPrompts(data); } },
    }, p.name)));
    const saved = promptSaved();
    if (!keepText) $("prompt-source").value = saved.text;
    $("prompt-origin").className = saved.custom ? "badge ok" : "badge";
    $("prompt-origin").textContent = saved.custom ? "your copy" : "the harness's own";
    $("prompt-reset").hidden = !saved.custom;
  }

  async function openPrompts() {
    try {
      renderPrompts(await api("/api/prompts"));
    } catch (error) {
      notice(error.message, true);
    }
  }

  async function savePrompt(reset) {
    if (reset && !confirm(`Delete your copy of ${promptName} and use the harness's own again?`)) return;
    try {
      const body = reset ? { name: promptName, reset: true } : { name: promptName, text: $("prompt-source").value };
      renderPrompts(await api("/api/prompts", body));
      notice(reset ? `${promptName}: the next task uses the harness's own.` : `Saved ${promptName}; the next task uses it.`);
    } catch (error) {
      notice(error.message, true);
    }
  }

  // Skills

  let skills = { skills: [], template: "" };
  let skillName = null; // the skill being edited; null for a new one

  function renderSkills(data) {
    skills = data;
    $("skills-dir").textContent = `${data.dir}/`;
    $("skill-list").replaceChildren(...data.skills.map((s) => el("li", {},
      el("button", { type: "button", class: "link", "aria-current": s.name === skillName ? "true" : null,
        onclick: () => { if (s.name !== skillName && leave()) editSkill(s.name); } },
      el("span", {}, s.name), s.error ? el("span", { class: "badge bad" }, "cannot be used") : null))));
    if (!data.skills.length) $("skill-list").append(el("li", { class: "muted small" }, "No skills yet."));
  }

  function editSkill(name) {
    const skill = skills.skills.find((s) => s.name === name);
    skillName = skill ? name : null;
    $("skill-name").value = skill ? name : "";
    $("skill-name").readOnly = Boolean(skill);
    $("skill-name-field").classList.toggle("fixed", Boolean(skill));
    $("skill-text").value = skill ? skill.text : (skills.template || "---\nname: \ndescription: Use for ...\n---\n");
    $("skill-error").hidden = !skill?.error;
    $("skill-error").textContent = skill?.error || "";
    $("skill-delete").hidden = !skill;
    renderSkills(skills);
    if (!skill) $("skill-name").focus();
  }

  async function openSkills() {
    try {
      renderSkills(await api("/api/skills"));
      editSkill(skills.skills.some((s) => s.name === skillName) ? skillName : skills.skills[0]?.name ?? null);
    } catch (error) {
      notice(error.message, true);
    }
  }

  // A new skill's name goes into its front matter as the folder's name, so the two always match.
  function nameIntoText() {
    if (skillName !== null) return;
    $("skill-text").value = $("skill-text").value.replace(/^(---\s*\n(?:.*\n)*?)name:.*$/m, `$1name: ${$("skill-name").value}`);
  }

  async function saveSkill(remove) {
    const name = skillName ?? $("skill-name").value.trim();
    if (remove && !confirm(`Delete the skill ${name}? Its SKILL.md is removed and cannot be brought back.`)) return;
    const action = remove ? "delete" : skillName === null ? "create" : "save";
    try {
      const data = await api("/api/skills", { name, action, text: $("skill-text").value });
      skills = data;
      editSkill(remove ? data.skills[0]?.name ?? null : name);
      notice(remove ? `Deleted ${name}.` : `Saved ${name}; the next task lists it.`);
    } catch (error) {
      notice(error.message, true);
    }
  }

  const skillText = () => (skills.skills.find((s) => s.name === skillName)?.text ?? null);
  editors.push(() => current === "prompts" && promptSaved() && $("prompt-source").value !== promptSaved().text);
  editors.push(() => current === "skills" && skillName !== null && $("skill-text").value !== skillText());

  document.addEventListener("DOMContentLoaded", () => {
    const tabList = [...document.querySelectorAll("#manage [role=tab]")];
    tabList.forEach((button, i) => {
      button.addEventListener("click", () => select(button.id.slice(4)));
      button.addEventListener("keydown", (event) => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
        if (!step) return;
        const next = tabList[(i + step + tabList.length) % tabList.length];
        next.focus();
        select(next.id.slice(4));
      });
    });
    $("open-manage").addEventListener("click", () => App.show("manage"));
    $("panel-settings").addEventListener("submit", saveSettings);
    $("default-model").addEventListener("change", (event) => efforts(event.target.value, $("default-effort").value));
    $("default-auto").addEventListener("change", (event) => { $("auto-warning").hidden = !event.target.checked; });
    $("prompt-save").addEventListener("click", () => savePrompt(false));
    $("prompt-reset").addEventListener("click", () => savePrompt(true));
    $("skill-new").addEventListener("click", () => { if (leave()) editSkill(null); });
    $("skill-name").addEventListener("input", nameIntoText);
    $("skill-save").addEventListener("click", () => saveSkill(false));
    $("skill-delete").addEventListener("click", () => saveSkill(true));
  });

  tab("settings", openSettings);
  tab("prompts", openPrompts);
  tab("skills", openSkills);
  App.view("manage", (name) => select(tabs[name] ? name : current));

  return { tab, envFile };
})();
