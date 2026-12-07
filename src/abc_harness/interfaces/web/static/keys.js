// The Manage view's API keys tab: per provider, the key its models need, set or not, and where to get it; and the
// Modal token. A key is sent once, when saved, and never comes back: the fields are cleared after saving,
// nothing is kept in the browser, and the server answers only "set" or "not set".
"use strict";

(() => {
  const { api, el, notice } = App;
  const $ = (id) => document.getElementById(id);

  function row(provider, models, key, isSet, where, place = "") {
    return el("tr", { class: place },
      el("td", {}, el("strong", {}, provider), models ? el("div", { class: "muted small" }, models.join(", ")) : null),
      el("td", {}, el("code", {}, key), where ? el("div", { class: "muted small" }, `From ${where}`) : null),
      el("td", {}, el("span", { class: isSet ? "badge ok" : "badge" }, isSet ? "set" : "not set")),
      el("td", {}, el("input", { type: "password", name: key, autocomplete: "off", spellcheck: "false",
        placeholder: isSet ? "replace" : "paste the key" })));
  }

  function render(data) {
    Manage.envFile(data.env_file);
    $("key-table").querySelector("tbody").replaceChildren(
      ...data.providers.map((p) => row(p.provider, p.models, p.key, p.set, p.where)),
      ...data.modal.map((m, i) => row(i === 0 ? "Modal" : "", null, m.key, m.set, m.where,
        data.modal.length > 1 ? (i === 0 ? "continues" : "continued") : "")));
  }

  async function show() {
    try {
      render(await api("/api/keys"));
    } catch (error) {
      notice(error.message, true);
    }
  }

  async function save(event) {
    event.preventDefault();
    const inputs = [...$("panel-keys").querySelectorAll("input[type=password]")];
    const values = {};
    for (const input of inputs) if (input.value.trim()) values[input.name] = input.value;
    const body = { values };
    try {
      const data = await api("/api/keys", body);
      render(data);
      notice(`Saved ${data.saved.join(", ")}.`);
    } catch (error) {
      notice(error.message, true);
    } finally {
      for (const input of inputs) input.value = "";
    }
  }

  document.addEventListener("DOMContentLoaded", () => $("panel-keys").addEventListener("submit", save));
  Manage.tab("keys", show);
})();
