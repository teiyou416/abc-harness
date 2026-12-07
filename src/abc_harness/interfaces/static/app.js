// The page shell: tabs, the JSON helper every view uses, and short notices. Each view (sessions.js, and the
// others) registers itself with App.view(name, show) and is shown when its tab is picked.
"use strict";

const App = (() => {
  const views = {};

  async function api(path, body) {
    const options = body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    };
    const response = await fetch(path, options);
    const data = await response.json().catch(() => ({ error: `${response.status} ${response.statusText}` }));
    if (!response.ok) throw new Error(data.error || `${response.status} ${response.statusText}`);
    return data;
  }

  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (key === "class") node.className = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else if (value !== false && value !== null && value !== undefined) node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children.flat()) {
      if (child !== null && child !== undefined) node.append(child instanceof Node ? child : String(child));
    }
    return node;
  }

  let toastTimer = null;
  function notice(text, bad = false) {
    const toast = document.getElementById("toast");
    toast.textContent = text;
    toast.className = bad ? "bad" : "";
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, bad ? 8000 : 3000);
  }

  function show(name) {
    if (!views[name]) return;
    for (const button of document.querySelectorAll("#tabs button")) button.classList.toggle("active", button.dataset.tab === name);
    for (const section of document.querySelectorAll("section.tab")) section.hidden = section.id !== name;
    if (location.hash !== `#${name}`) history.replaceState(null, "", `#${name}`);
    views[name]();
  }

  function view(name, onShow) {
    views[name] = onShow;
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("tabs").addEventListener("click", (event) => {
      if (event.target.dataset.tab) show(event.target.dataset.tab);
    });
    window.addEventListener("hashchange", () => show(location.hash.slice(1)));
    const first = location.hash.slice(1);
    show(views[first] ? first : document.querySelector("#tabs button").dataset.tab);
  });

  const hasView = (name) => name in views;

  return { api, el, notice, show, view, hasView };
})();
