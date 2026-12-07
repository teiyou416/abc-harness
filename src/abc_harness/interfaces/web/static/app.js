// The page shell: the sessions on the left, one view in the middle (chat, reader or keys), the workspace on the
// right; the JSON helper every view uses, and short notices. Each view registers itself with App.view(name, show).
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

  // The main column shows one view at a time: the chat, a file from the workspace (reader), or the keys.
  // Only the chat and the keys have an address of their own; a reload of a file goes back to the chat.
  function show(name, ...args) {
    if (!views[name]) return;
    for (const section of document.querySelectorAll("section.view")) section.hidden = section.id !== name;
    const address = name === "reader" ? "#chat" : `#${name}`;
    if (location.hash !== address) history.replaceState(null, "", address);
    drawer(null);
    views[name](...args);
  }

  function view(name, onShow) {
    views[name] = onShow;
  }

  // On a narrow window the sessions and the workspace are drawers over the chat; one is open at a time.
  // On a wide window each is a column its button (Sessions, Files) hides and shows; the browser remembers which.
  const SIDES = {
    history: { button: "toggle-history", drawerAt: window.matchMedia("(max-width: 820px)"), hidden: "history-collapsed" },
    workspace: { button: "toggle-files", drawerAt: window.matchMedia("(max-width: 1180px)"), hidden: "files-collapsed" },
  };
  const remembered = (side) => `abc-harness.${SIDES[side].hidden}`;

  function drawer(id) {
    for (const [side, { button, drawerAt, hidden }] of Object.entries(SIDES)) {
      document.getElementById(side).classList.toggle("open", side === id);
      const expanded = drawerAt.matches ? side === id : !document.body.classList.contains(hidden);
      document.getElementById(button).setAttribute("aria-expanded", String(expanded));
    }
    document.getElementById("scrim").hidden = id === null;
  }

  function toggle(side) {
    const { drawerAt, hidden } = SIDES[side];
    if (drawerAt.matches) {
      drawer(document.getElementById(side).classList.contains("open") ? null : side);
      return;
    }
    const hide = !document.body.classList.contains(hidden);
    document.body.classList.toggle(hidden, hide);
    try { localStorage.setItem(remembered(side), hide ? "1" : ""); } catch { /* storage off: not remembered */ }
    drawer(null);
  }

  document.addEventListener("DOMContentLoaded", () => {
    const $ = (id) => document.getElementById(id);
    for (const [side, { button, drawerAt, hidden }] of Object.entries(SIDES)) {
      try { document.body.classList.toggle(hidden, localStorage.getItem(remembered(side)) === "1"); } catch { /* none */ }
      $(button).addEventListener("click", () => toggle(side));
      drawerAt.addEventListener("change", () => drawer(null));
    }
    $("scrim").addEventListener("click", () => drawer(null));
    $("open-keys").addEventListener("click", () => show("keys"));
    for (const back of document.querySelectorAll("#reader-close, .reader-back")) back.addEventListener("click", () => show("chat"));
    document.addEventListener("keydown", (event) => { if (event.key === "Escape") drawer(null); });
    window.addEventListener("hashchange", () => show(location.hash.slice(1)));
    const first = location.hash.slice(1);
    show(views[first] && first !== "reader" ? first : "chat");
  });

  const hasView = (name) => name in views;

  return { api, el, notice, show, view, hasView, drawer };
})();
