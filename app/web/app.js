"use strict";
/* ---------------------------------------------------------------- icons */
const ICONS = {
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5"/><path d="M12 3v12"/>',
  play: '<path d="M7 4.5v15a1 1 0 0 0 1.5.86l12-7.5a1 1 0 0 0 0-1.72l-12-7.5A1 1 0 0 0 7 4.5z" fill="currentColor" stroke="none"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" stroke="none"/>',
  more: '<circle cx="12" cy="5" r="1.6" fill="currentColor"/><circle cx="12" cy="12" r="1.6" fill="currentColor"/><circle cx="12" cy="19" r="1.6" fill="currentColor"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
  copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15 6.7L3 16"/><path d="M3 21v-5h5"/>',
  activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  folder: '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13c0 1.1.9 2 2 2Z"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M10 11v6M14 11v6"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/>',
  puzzle: '<path d="M19.4 13.5c.9 0 1.6-.7 1.6-1.6s-.7-1.6-1.6-1.6H18V6a1 1 0 0 0-1-1h-4.3V3.6C12.7 2.7 12 2 11.1 2S9.5 2.7 9.5 3.6V5H5a1 1 0 0 0-1 1v4.3h1.4c.9 0 1.6.7 1.6 1.6s-.7 1.6-1.6 1.6H4V18a1 1 0 0 0 1 1h4.5v-1.4c0-.9.7-1.6 1.6-1.6s1.6.7 1.6 1.6V19H17a1 1 0 0 0 1-1v-4.5z"/>',
  star: '<path d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5L2.5 9.4l6.6-.9z"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
  cookie: '<path d="M12 2a10 10 0 1 0 10 10 4 4 0 0 1-5-5 4 4 0 0 1-5-5"/><path d="M8.5 8.5h.01M16 15.5h.01M12 12h.01M11 17h.01M7 14h.01"/>',
  shuffle: '<path d="M2 18h1.4c1.3 0 2.5-.6 3.3-1.7l6.1-8.6c.7-1.1 2-1.7 3.3-1.7H22"/><path d="m18 2 4 4-4 4"/><path d="M2 6h1.9c1.5 0 2.9.9 3.6 2.2"/><path d="M22 18h-5.9c-1.3 0-2.6-.7-3.3-1.8l-.5-.8"/><path d="m18 14 4 4-4 4"/>',
  archive: '<rect x="2" y="3" width="20" height="5" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
  key: '<circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6M15.5 7.5l3 3L22 7l-3-3"/>',
  windows: '<path d="M3 5.5 10.5 4.5v7H3zM12 4.3 21 3v8.5h-9zM3 12.5h7.5v7L3 18.5zM12 12.5h9V21l-9-1.3z" fill="currentColor" stroke="none"/>',
  apple: '<path d="M16.4 12.6c0-2.4 2-3.6 2.1-3.7-1.1-1.7-2.9-1.9-3.5-1.9-1.5-.2-2.9.9-3.7.9-.8 0-1.9-.9-3.2-.8-1.6 0-3.1 1-4 2.4-1.7 3-.4 7.4 1.2 9.8.8 1.2 1.8 2.5 3 2.4 1.2 0 1.7-.8 3.1-.8 1.5 0 1.9.8 3.2.8 1.3 0 2.1-1.2 2.9-2.4.9-1.4 1.3-2.7 1.3-2.8 0 0-2.4-1-2.4-3.9zM14 5.5c.7-.8 1.1-1.9 1-3-1 0-2.1.6-2.8 1.4-.6.7-1.2 1.8-1 2.9 1 .1 2.1-.5 2.8-1.3z" fill="currentColor" stroke="none"/>',
  linux: '<path d="M12 2c-2.2 0-3.6 1.8-3.6 4.4 0 1.5.3 2.3-.6 3.7C6.6 12 5 14 5 16.5c0 .9.2 1.6.5 2.2-.6.3-1.5.6-1.5 1.4 0 1.2 2.4 1.4 3.6 1.9 1 .4 2 0 2.6-.6h3.6c.6.6 1.6 1 2.6.6 1.2-.5 3.6-.7 3.6-1.9 0-.8-.9-1.1-1.5-1.4.3-.6.5-1.3.5-2.2 0-2.5-1.6-4.5-2.8-6.4-.9-1.4-.6-2.2-.6-3.7C15.6 3.8 14.2 2 12 2z" fill="currentColor" stroke="none"/>',
};
const icon = (n) => `<span class="ico">${ICONS[n] ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[n]}</svg>` : ""}</span>`;
const hydrateIcons = (root = document) => root.querySelectorAll("[data-icon]").forEach((el) => {
  el.outerHTML = icon(el.dataset.icon);
});

/* ---------------------------------------------------------------- helpers */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let api = null;
const call = async (name, ...args) => {
  try { return await api[name](...args); } catch (e) { toast(String(e?.message || e), "err"); throw e; }
};
const plural = (n, a, b, c) => { const m10 = n % 10, m100 = n % 100; return m10 === 1 && m100 !== 11 ? a : m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20) ? b : c; };

function ago(iso) {
  if (!iso) return "";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "только что";
  const m = Math.floor(s / 60), h = Math.floor(m / 60), d = Math.floor(h / 24);
  if (m < 60) return `${m} ${plural(m, "минуту", "минуты", "минут")} назад`;
  if (h < 24) return `${h} ${plural(h, "час", "часа", "часов")} назад`;
  if (d < 30) return `${d} ${plural(d, "день", "дня", "дней")} назад`;
  return new Date(iso).toLocaleDateString("ru-RU");
}
const readFile = (file, asText) => new Promise((res, rej) => {
  const r = new FileReader();
  r.onload = () => res(asText ? r.result : String(r.result).split(",")[1]);
  r.onerror = () => rej(r.error);
  asText ? r.readAsText(file) : r.readAsDataURL(file);
});
async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch (_) {
    const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
    const ok = document.execCommand("copy"); ta.remove(); return ok;
  }
}

function toast(text, kind = "ok") {
  const t = document.createElement("div");
  t.className = `toast ${kind}`;
  t.innerHTML = icon(kind === "err" ? "alert" : kind === "info" ? "info" : "check") + `<span>${esc(text)}</span>`;
  $("#toasts").appendChild(t);
  setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 300); }, kind === "err" ? 6000 : 3200);
}

const TAG_COLORS = [["#8ea0ff", "rgba(107,123,255,.16)"], ["#5fe3a1", "rgba(47,207,122,.14)"], ["#ffc46b", "rgba(255,181,71,.15)"],
  ["#ff8a96", "rgba(255,93,108,.14)"], ["#d2a8ff", "rgba(154,107,255,.17)"], ["#6fd8ff", "rgba(64,190,255,.15)"]];
const tagStyle = (t) => { let h = 0; for (const c of t) h = (h * 31 + c.charCodeAt(0)) >>> 0; const [fg, bg] = TAG_COLORS[h % TAG_COLORS.length]; return `color:${fg};background:${bg}`; };
const OS_ICON = { windows: "windows", macos: "apple", linux: "linux" };
const OS_NAME = { windows: "Windows", macos: "macOS", linux: "Linux" };

/* ---------------------------------------------------------------- state */
const S = {
  page: "profiles",
  profiles: [],
  proxies: [],
  selected: new Set(),
  selectedPx: new Set(),
  filter: "all",
  search: "",
  editing: null,         // profile id or null (new)
  form: { proxyMode: "none", proxyType: "http", os: "windows", color: "" },
  sort: { key: "", dir: 1 },
  colors: [""],
  extensions: [],
  setupReady: false,
  cookiesFor: [],
};

/* ---------------------------------------------------------------- navigation */
function showPage(page) {
  S.page = page;
  $$(".nav-item").forEach((a) => a.classList.toggle("active", a.dataset.page === page));
  $("#page-profiles").hidden = page !== "profiles";
  $("#page-proxies").hidden = page !== "proxies";
  $("#page-extensions").hidden = page !== "extensions";
  closeMenu();
  if (page === "proxies") loadProxies();
  if (page === "extensions") loadExtensions();
  renderBulk();
}

/* ---------------------------------------------------------------- profiles */
async function loadProfiles() {
  S.profiles = await call("list_profiles");
  for (const id of [...S.selected]) if (!S.profiles.some((p) => p.id === id)) S.selected.delete(id);
  renderProfiles();
}

function filteredProfiles() {
  const q = S.search.trim().toLowerCase();
  return S.profiles.filter((p) => {
    if (S.filter === "running" && !p.running) return false;
    if (S.filter === "noproxy" && p.proxy) return false;
    if (S.filter === "error" && p.state !== "error") return false;
    if (S.filter.startsWith("tag:") && !p.tags.includes(S.filter.slice(4))) return false;
    if (!q) return true;
    const hay = [p.name, p.notes, p.proxy_info?.host, p.last_ip, p.last_country, ...p.tags].join(" ").toLowerCase();
    return hay.includes(q);
  }).sort((a, b) => {
    if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
    const { key, dir } = S.sort;
    if (!key) return 0;
    const ORDER = { running: 0, starting: 1, checking: 2, error: 3, idle: 4 };
    const val = (p) => key === "state" ? ORDER[p.state] : key === "proxy" ? (p.proxy_info ? `${p.proxy_info.host}` : "\uffff")
      : key === "last_launch" ? (p.last_launch || "") : String(p[key] || "").toLowerCase();
    const va = val(a), vb = val(b);
    if (key === "last_launch") return (va < vb ? 1 : va > vb ? -1 : 0) * dir;
    return (va < vb ? -1 : va > vb ? 1 : 0) * dir;
  });
}

function renderFilters() {
  const tags = [...new Set(S.profiles.flatMap((p) => p.tags))].sort();
  const items = [["all", "Все", S.profiles.length], ["running", "Запущенные", S.profiles.filter((p) => p.running).length],
    ["noproxy", "Без прокси", S.profiles.filter((p) => !p.proxy).length]];
  const errors = S.profiles.filter((p) => p.state === "error").length;
  if (errors) items.push(["error", "С ошибкой", errors]);
  for (const t of tags) items.push([`tag:${t}`, `# ${t}`, S.profiles.filter((p) => p.tags.includes(t)).length]);
  if (!items.some(([k]) => k === S.filter)) S.filter = "all";
  $("#filters").innerHTML = items.map(([k, label, n]) =>
    `<button class="chip-filter ${S.filter === k ? "active" : ""}" data-filter="${esc(k)}">${esc(label)}<span class="n">${n}</span></button>`).join("");
}

function statusChip(p) {
  const labels = { running: "Запущен", starting: "Запуск…", checking: "Проверка…", idle: "Остановлен", error: "Ошибка" };
  let text = labels[p.state] || p.status_text;
  if (p.state === "idle" && p.status_text.startsWith("прокси OK")) return `<span class="status ok" title="${esc(p.status_text)}"><span class="dot"></span>Прокси OK</span>`;
  return `<span class="status ${p.state}" title="${esc(p.status_text)}"><span class="dot"></span>${esc(text)}</span>`;
}

function proxyCell(p) {
  if (!p.proxy_info) return `<span class="faint">Без прокси</span>`;
  const x = p.proxy_info;
  const sub = p.last_ip ? `<div class="proxy-sub">${p.last_country ? `<span class="cc">${esc(p.last_country)}</span>` : ""}${esc(p.last_ip)}</div>`
    : `<div class="proxy-sub faint">не проверен</div>`;
  return `<div class="proxy-cell"><div class="proxy-line"><span class="scheme ${esc(x.scheme)}">${esc(x.scheme)}</span>${esc(x.host)}:${x.port}${x.auth ? `<span title="С авторизацией">${icon("key").replace('class="ico"', 'class="ico key"')}</span>` : ""}</div>${sub}</div>`;
}

function renderProfiles() {
  renderFilters();
  const list = filteredProfiles();
  $("#cnt-profiles").textContent = S.profiles.length;
  $("#cnt-running").textContent = S.profiles.filter((p) => p.running).length;
  $("#profiles-empty").hidden = S.profiles.length > 0;
  $("#profiles-table").hidden = S.profiles.length === 0;
  $("#profiles-body").innerHTML = list.map((p) => `
    <tr data-id="${p.id}" class="${S.selected.has(p.id) ? "selected" : ""}">
      <td><label class="check"><input type="checkbox" data-check ${S.selected.has(p.id) ? "checked" : ""}><span></span></label></td>
      <td><div class="pname">
        <div class="os-badge ${p.color ? "colored" : ""}" title="${OS_NAME[p.os] || p.os}" style="${p.color ? `color:${p.color};border-color:${p.color}66;background:${p.color}1f` : ""}">${icon(OS_ICON[p.os] || "globe")}</div>
        <div><div class="pname-title-row"><span class="pname-title" data-edit>${esc(p.name)}</span>
          <button class="star ${p.pinned ? "on" : ""}" data-pin title="${p.pinned ? "Открепить" : "Закрепить сверху"}">${icon("star")}</button></div>
        ${p.tags.length ? `<div class="tags">${p.tags.map((t) => `<span class="tag" style="${tagStyle(t)}">${esc(t)}</span>`).join("")}</div>` : ""}</div></div></td>
      <td>${statusChip(p)}</td>
      <td>${proxyCell(p)}</td>
      <td class="launch-cell">${p.last_launch ? `${esc(ago(p.last_launch))}<small>${p.launches} ${plural(p.launches, "запуск", "запуска", "запусков")}${p.tabs ? ` · ${p.tabs} ${plural(p.tabs, "вкладка", "вкладки", "вкладок")}` : ""}</small>` : '<span class="faint">ещё не запускался</span>'}</td>
      <td><div class="notes-cell" title="${esc(p.notes)}">${esc(p.notes) || '<span class="faint">—</span>'}</div></td>
      <td class="actions">
        ${p.running ? `<button class="btn btn-sm btn-stop" data-stop>${icon("stop")}Стоп</button>`
                    : `<button class="btn btn-sm btn-start" data-start>${icon("play")}Запустить</button>`}
        <button class="icon-btn" data-menu title="Ещё">${icon("more")}</button>
      </td>
    </tr>`).join("") || (S.profiles.length ? `<tr><td colspan="7" class="muted" style="text-align:center;padding:40px">Ничего не найдено</td></tr>` : "");
  $$("#profiles-table th[data-sort]").forEach((th) => {
    th.classList.toggle("asc", S.sort.key === th.dataset.sort && S.sort.dir === 1);
    th.classList.toggle("desc", S.sort.key === th.dataset.sort && S.sort.dir === -1);
  });
  $("#btn-stop-all").hidden = !S.profiles.some((p) => p.running);
  const all = $("#check-all"), vis = list.map((p) => p.id), selVis = vis.filter((id) => S.selected.has(id));
  all.checked = vis.length > 0 && selVis.length === vis.length;
  all.indeterminate = selVis.length > 0 && selVis.length < vis.length;
  renderBulk();
}

async function pollState() {
  if (!api) return;
  try {
    const res = await api.get_state();
    renderSetup(res.setup);
    const st = res.profiles;
    let changed = Object.keys(st).length !== S.profiles.length;
    for (const p of S.profiles) {
      const s = st[p.id];
      if (!s) { changed = true; continue; }
      if (s.state === "error" && p.state !== "error") toast(`«${p.name}»: ${s.status_text.replace(/^ошибка:\s*/, "")}`, "err");
      if (s.state === "running" && p.state === "starting") toast(`«${p.name}» запущен`);
      for (const k of Object.keys(s)) if (p[k] !== s[k]) { p[k] = s[k]; changed = true; }
    }
    if (changed) {
      if (Object.keys(st).length !== S.profiles.length) await loadProfiles(); else renderProfiles();
    }
    if (S.page === "proxies" && S.proxies.some((x) => x.status === "checking")) loadProxies();
    if (S.page === "profiles" && changed === false && Math.random() < 0.02) renderProfiles(); // refresh "N минут назад"
  } catch (_) { /* ignore */ }
}

function renderSetup(s) {
  if (!s) return;
  S.setupReady = s.state === "ready";
  const b = $("#setup-banner");
  b.hidden = S.setupReady;
  if (S.setupReady) return;
  b.classList.toggle("error", s.state === "error");
  $("#setup-text").textContent = s.message;
  $("#setup-spin").hidden = s.state === "error";
  $("#setup-retry").hidden = s.state !== "error";
}

/* ---------------------------------------------------------------- row menu */
let menuFor = null;
function openMenu(btn, id) {
  const p = S.profiles.find((x) => x.id === id);
  if (!p) return;
  menuFor = id;
  const m = $("#row-menu");
  m.innerHTML = `
    <button data-m="edit">${icon("edit")}Изменить</button>
    <button data-m="clone">${icon("copy")}Клонировать</button>
    <button data-m="check">${icon("activity")}Проверить прокси</button>
    ${p.change_ip_url ? `<button data-m="changeip">${icon("shuffle")}Сменить IP</button>` : ""}
    <button data-m="cookies">${icon("cookie")}Cookies: импорт / экспорт</button>
    <button data-m="regen">${icon("refresh")}Новый отпечаток</button>
    ${p.tabs ? `<button data-m="cleartabs">${icon("x")}Забыть вкладки (${p.tabs})</button>` : ""}
    <hr>
    <button data-m="export">${icon("archive")}Экспорт профиля в файл</button>
    <button data-m="copyproxy" ${p.proxy ? "" : "hidden"}>${icon("copy")}Копировать прокси</button>
    <button data-m="folder">${icon("folder")}Открыть папку профиля</button>
    <hr><button data-m="delete" class="danger">${icon("trash")}Удалить</button>`;
  m.hidden = false;
  const r = btn.getBoundingClientRect(), mh = m.offsetHeight, mw = m.offsetWidth;
  m.style.left = `${Math.max(8, r.right - mw)}px`;
  m.style.top = `${r.bottom + 6 + mh > innerHeight ? r.top - mh - 6 : r.bottom + 6}px`;
}
function closeMenu() { $("#row-menu").hidden = true; menuFor = null; }

async function menuAction(action, ids) {
  const one = S.profiles.find((p) => p.id === ids[0]);
  switch (action) {
    case "edit": openDrawer(ids[0]); break;
    case "start": {
      const r = await call("launch", ids);
      if (!r.ok) { toast(r.error, "info"); break; }
      if (r.count) toast(ids.length > 1 ? `Запускаю ${r.count} ${plural(r.count, "профиль", "профиля", "профилей")}` : `Запускаю «${one?.name}»`, "info");
      break;
    }
    case "stop": await call("stop", ids); break;
    case "clone": await call("clone_profiles", ids); toast(ids.length > 1 ? "Профили клонированы" : "Профиль клонирован"); await loadProfiles(); break;
    case "check": await call("check_profiles", ids); break;
    case "changeip": { const r = await call("change_ip", ids[0]); if (!r.ok) toast(r.error, "err"); else toast("Меняю IP…", "info"); break; }
    case "cookies": openCookies(ids, "import"); break;
    case "cleartabs": await call("clear_tabs", ids[0]); toast("Сохранённые вкладки очищены"); await loadProfiles(); break;
    case "pin": await call("toggle_pin", ids[0]); await loadProfiles(); break;
    case "copyproxy": if (await copyText(one.proxy)) toast("Прокси скопирован"); break;
    case "export": {
      const r = await call("export_profile", ids[0]);
      if (!r.ok) toast(r.error, "err"); else if (!r.cancelled) toast(`Профиль сохранён: ${r.path}`);
      break;
    }
    case "regen": {
      const r = await call("regenerate_fingerprints", ids);
      toast(r.count ? "Новый отпечаток сгенерирован, cookies сохранены" : "Запущенные профили пропущены", r.count ? "ok" : "info");
      break;
    }
    case "folder": { const r = await call("open_folder", ids[0]); if (!r.ok) toast(r.error, "err"); break; }
    case "delete": {
      const names = ids.length === 1 ? `«${one?.name}»` : `${ids.length} ${plural(ids.length, "профиль", "профиля", "профилей")}`;
      if (await confirmBox(`Удалить ${names}?`, "Cookies, история и отпечаток будут удалены безвозвратно. Запущенные профили пропускаются.")) {
        const r = await call("delete_profiles", ids);
        ids.forEach((id) => S.selected.delete(id));
        toast(`Удалено: ${r.count}`);
        await loadProfiles();
      }
      break;
    }
  }
  pollState();
}

/* ---------------------------------------------------------------- bulk bar */
function renderBulk() {
  const isProfiles = S.page === "profiles";
  const set = isProfiles ? S.selected : S.selectedPx;
  const bar = $("#bulkbar");
  bar.hidden = set.size === 0;
  document.body.classList.toggle("has-bulk", set.size > 0);
  if (!set.size) return;
  $("#bulk-count").textContent = `Выбрано: ${set.size}`;
  $("#bulk-actions").innerHTML = isProfiles
    ? `<button class="btn btn-sm btn-start" data-bulk="start">${icon("play")}Запустить</button>
       <button class="btn btn-sm btn-ghost" data-bulk="stop">${icon("stop")}Остановить</button>
       <button class="btn btn-sm btn-ghost" data-bulk="check">${icon("activity")}Прокси</button>
       <button class="btn btn-sm btn-ghost" data-bulk="cookies">${icon("cookie")}Cookies</button>
       <button class="btn btn-sm btn-ghost" data-bulk="clone">${icon("copy")}Клонировать</button>
       <button class="btn btn-sm btn-ghost" data-bulk="regen">${icon("refresh")}Отпечаток</button>
       <button class="btn btn-sm btn-stop" style="min-width:0" data-bulk="delete">${icon("trash")}Удалить</button>`
    : `<button class="btn btn-sm btn-ghost" data-bulk="pxcheck">${icon("activity")}Проверить</button>
       <button class="btn btn-sm btn-stop" style="min-width:0" data-bulk="pxdelete">${icon("trash")}Удалить</button>`;
}

/* ---------------------------------------------------------------- drawer (create / edit) */
function setSeg(container, attr, value) {
  $$(`[data-${attr}]`, container).forEach((b) => b.classList.toggle("active", b.dataset[attr] === value));
}
function switchTab(tab) {
  $$("#drawer-tabs .tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === tab));
  $$("#profile-form .tab-pane").forEach((p) => { p.hidden = p.dataset.pane !== tab; });
}
function setProxyMode(mode) {
  S.form.proxyMode = mode;
  setSeg($("#proxy-mode"), "mode", mode);
  $("#proxy-saved").hidden = mode !== "saved";
  $("#proxy-new").hidden = mode !== "new";
  $("#proxy-check-row").hidden = mode === "none";
  $("#change-ip-row").hidden = mode === "none";
  $("#proxy-result").innerHTML = "";
}
function setColor(c) {
  S.form.color = c;
  $("#colors").innerHTML = S.colors.map((x) => `<button type="button" data-color="${x}" class="${x === c ? "active" : ""}" title="${x ? "" : "Без цвета"}" style="${x ? `background:${x};outline-color:${x}` : ""}">${x ? "" : icon("x")}</button>`).join("");
}
function setOs(os) { S.form.os = os; setSeg($("#os-cards"), "os", os); renderFp(); }

async function renderFp() {
  const card = $("#fp-card");
  const p = S.profiles.find((x) => x.id === S.editing);
  if (!p) {
    card.innerHTML = `<div class="fp-empty">Уникальный отпечаток для ${OS_NAME[S.form.os]} будет сгенерирован при сохранении: User-Agent, экран, видеокарта (WebGL), ядра процессора, память, шрифты, голоса и медиаустройства. Он не будет меняться между запусками.</div>`;
    $("#btn-regen").hidden = true;
    return;
  }
  $("#btn-regen").hidden = false;
  if (S.form.os !== p.os) {
    card.innerHTML = `<div class="fp-empty">ОС изменена на ${OS_NAME[S.form.os]}: при сохранении будет сгенерирован новый отпечаток.</div>`;
    return;
  }
  card.innerHTML = `<div class="fp-empty"><span class="spinner"></span></div>`;
  const fp = await call("fingerprint", p.id);
  if (fp.error) { card.innerHTML = `<div class="fp-empty">${esc(fp.error)}</div>`; return; }
  const rows = [["User-Agent", fp.userAgent], ["Платформа", fp.platform], ["Экран", fp.screen],
    ["Процессор", fp.cores ? `${fp.cores} ${plural(fp.cores, "ядро", "ядра", "ядер")}` : ""], ["Память", fp.memory ? `${fp.memory} ГБ` : ""],
    ["Видеокарта", fp.gpu], ["Шрифты", fp.fonts ? `${fp.fonts} шт.` : ""]].filter(([, v]) => v);
  card.innerHTML = rows.map(([k, v]) => `<div class="fp-row"><span class="k">${k}</span><span class="v">${esc(v)}</span></div>`).join("");
}

async function openDrawer(id = null) {
  closeMenu();
  S.editing = id;
  const p = S.profiles.find((x) => x.id === id) || { name: "", tags: [], start_url: "", notes: "", locale: "", geoip: true, block_webrtc: false,
    block_images: false, os: "windows", proxy: "", change_ip_url: "", color: "", restore_tabs: true, use_extensions: true, economy: false, tabs: 0 };
  if (id && p.running) toast("Профиль запущен: можно менять название, теги и заметку", "info");
  $("#drawer-title").textContent = id ? "Редактирование профиля" : "Новый профиль";
  const f = $("#profile-form");
  f.name.value = p.name; f.tags.value = p.tags.join(", "); f.start_url.value = p.start_url; f.notes.value = p.notes;
  f.locale.value = p.locale; f.geoip.checked = p.geoip; f.block_webrtc.checked = p.block_webrtc; f.block_images.checked = p.block_images;
  f.change_ip_url.value = p.change_ip_url || ""; f.restore_tabs.checked = p.restore_tabs; f.use_extensions.checked = p.use_extensions; f.economy.checked = p.economy;
  $("#tabs-info").textContent = p.tabs ? `(сейчас сохранено: ${p.tabs})` : "";
  setColor(p.color || "");
  S.proxies = await call("list_proxies");
  $("#cnt-proxies").textContent = S.proxies.length;
  const sel = $("#proxy-select");
  sel.innerHTML = S.proxies.length
    ? S.proxies.map((x) => `<option value="${esc(x.url)}">${esc(x.scheme.toUpperCase())} · ${esc(x.host)}:${x.port}${x.country ? ` · ${esc(x.country)}` : ""}${x.auth ? " 🔑" : ""}</option>`).join("")
    : `<option value="">Список прокси пуст</option>`;
  $("#proxy-input").value = "";
  S.form.proxyType = "http"; setSeg($("#proxy-type"), "type", "http");
  if (!p.proxy) setProxyMode("none");
  else if (S.proxies.some((x) => x.url === p.proxy)) { setProxyMode("saved"); sel.value = p.proxy; }
  else { setProxyMode("new"); $("#proxy-input").value = p.proxy; }
  switchTab("main");
  setOs(p.os);
  $("#drawer-overlay").hidden = false;
  setTimeout(() => f.name.focus(), 50);
}
function closeOverlays() { $$(".overlay").forEach((o) => { if (o.id !== "confirm-overlay") o.hidden = true; }); }

function currentProxy() {
  if (S.form.proxyMode === "saved") return { proxy: $("#proxy-select").value, proxy_type: "http" };
  if (S.form.proxyMode === "new") return { proxy: $("#proxy-input").value.trim(), proxy_type: S.form.proxyType };
  return { proxy: "", proxy_type: "http" };
}

async function saveProfile() {
  const f = $("#profile-form");
  const data = {
    name: f.name.value, tags: f.tags.value, start_url: f.start_url.value.trim(), notes: f.notes.value,
    locale: f.locale.value.trim(), geoip: f.geoip.checked, block_webrtc: f.block_webrtc.checked,
    block_images: f.block_images.checked, os: S.form.os, ...currentProxy(),
    change_ip_url: S.form.proxyMode === "none" ? "" : f.change_ip_url.value.trim(), color: S.form.color,
    restore_tabs: f.restore_tabs.checked, use_extensions: f.use_extensions.checked, economy: f.economy.checked,
  };
  if (!data.name.trim()) { switchTab("main"); f.name.focus(); toast("Введите название профиля", "err"); return; }
  if (S.form.proxyMode !== "none" && !data.proxy) { switchTab("proxy"); toast("Укажите прокси", "err"); return; }
  const btn = $("#btn-save");
  btn.disabled = true; const old = btn.innerHTML; btn.innerHTML = `<span class="spinner"></span>Сохраняю…`;
  try {
    const r = S.editing ? await call("update_profile", S.editing, data) : await call("create_profile", data);
    if (!r.ok) { toast(r.error, "err"); return; }
    toast(S.editing ? "Профиль сохранён" : "Профиль создан");
    closeOverlays();
    await loadProfiles();
  } finally { btn.disabled = false; btn.innerHTML = old; }
}

async function testProxy() {
  const { proxy, proxy_type } = currentProxy();
  const out = $("#proxy-result");
  if (!proxy) { out.className = "proxy-result err"; out.textContent = "Укажите прокси"; return; }
  out.className = "proxy-result"; out.innerHTML = `<span class="spinner"></span>Проверяю…`;
  const r = await call("test_proxy", proxy, proxy_type);
  if (r.ok) { out.className = "proxy-result ok"; out.innerHTML = `${icon("check")}${esc(r.ip)} ${r.country ? `<span class="cc">${esc(r.country)}</span>` : ""} <span class="muted">${esc(r.timezone)}</span>`; }
  else { out.className = "proxy-result err"; out.innerHTML = `${icon("alert")}${esc(r.error).slice(0, 140)}`; }
}

/* ---------------------------------------------------------------- confirm */
function confirmBox(title, text, okText = "Удалить") {
  return new Promise((resolve) => {
    const o = $("#confirm-overlay");
    $("#confirm-title").textContent = title; $("#confirm-text").textContent = text; $("#confirm-ok").textContent = okText;
    o.hidden = false;
    const done = (v) => { o.hidden = true; $("#confirm-ok").onclick = null; o.onclick = null; resolve(v); };
    $("#confirm-ok").onclick = () => done(true);
    o.onclick = (e) => { if (e.target === o || e.target.closest("[data-close]")) done(false); };
  });
}

/* ---------------------------------------------------------------- proxies page */
async function loadProxies() {
  S.proxies = await call("list_proxies");
  for (const id of [...S.selectedPx]) if (!S.proxies.some((x) => x.id === id)) S.selectedPx.delete(id);
  $("#cnt-proxies").textContent = S.proxies.length;
  $("#proxies-empty").hidden = S.proxies.length > 0;
  $("#proxies-body").closest("table").hidden = S.proxies.length === 0;
  const st = (x) => x.status === "ok" ? `<span class="status ok"><span class="dot"></span>Работает</span>`
    : x.status === "error" ? `<span class="status error" title="${esc(x.error)}"><span class="dot"></span>Не отвечает</span>`
    : x.status === "checking" ? `<span class="status checking"><span class="dot"></span>Проверка…</span>`
    : `<span class="status idle"><span class="dot"></span>Не проверен</span>`;
  $("#proxies-body").innerHTML = S.proxies.map((x) => `
    <tr data-pid="${x.id}" class="${S.selectedPx.has(x.id) ? "selected" : ""}">
      <td><label class="check"><input type="checkbox" data-pcheck ${S.selectedPx.has(x.id) ? "checked" : ""}><span></span></label></td>
      <td><div class="proxy-line"><span class="scheme ${esc(x.scheme)}">${esc(x.scheme)}</span>${esc(x.host)}:${x.port}${x.auth ? icon("key").replace('class="ico"', 'class="ico key"') : ""}</div></td>
      <td>${st(x)}</td>
      <td>${x.ip ? `<div class="proxy-sub" style="color:var(--text)">${x.country ? `<span class="cc">${esc(x.country)}</span>` : ""}${esc(x.ip)}</div>` : '<span class="faint">—</span>'}</td>
      <td class="muted">${esc(x.timezone) || '<span class="faint">—</span>'}</td>
      <td class="muted">${x.profiles}</td>
      <td class="actions">
        <button class="btn btn-sm btn-ghost" data-pxcheck>${icon("activity")}Проверить</button>
        <button class="icon-btn" data-pxdel title="Удалить">${icon("trash")}</button>
      </td>
    </tr>`).join("");
  const all = $("#check-all-px");
  all.checked = S.proxies.length > 0 && S.selectedPx.size === S.proxies.length;
  all.indeterminate = S.selectedPx.size > 0 && S.selectedPx.size < S.proxies.length;
  renderBulk();
}

function importTab(tab) {
  $$("#import-tabs .tab").forEach((t) => t.classList.toggle("active", t.dataset.itab === tab));
  $$("#import-overlay [data-ipane]").forEach((el) => { el.hidden = el.dataset.ipane !== tab; });
}
async function importProfileFile(file) {
  if (!file) return;
  try {
    const r = await call("import_profile_data", file.name, await readFile(file, false));
    if (!r.ok) { toast(r.error, "err"); return; }
    toast(`Профиль «${r.profile.name}» импортирован`);
    closeOverlays(); showPage("profiles"); await loadProfiles();
  } finally { $("#profile-file").value = ""; }
}
function openImport() {
  importTab("proxies");
  $("#import-text").value = "";
  $("#import-create").checked = S.page === "profiles";
  $("#import-prefix-row").hidden = !$("#import-create").checked;
  $("#import-overlay").hidden = false;
  setTimeout(() => $("#import-text").focus(), 50);
}
let importType = "http";
async function doImport() {
  const text = $("#import-text").value;
  if (!text.trim()) { toast("Вставьте хотя бы один прокси", "err"); return; }
  const create = $("#import-create").checked;
  const btn = $("#btn-import"); btn.disabled = true;
  try {
    const r = await call("import_proxies", text, importType, create, $("#import-prefix").value);
    if (!r.ok) { toast(r.error, "err"); return; }
    toast(create ? `Добавлено прокси и создано профилей: ${r.count}` : `Добавлено прокси: ${r.count}`);
    closeOverlays();
    await loadProfiles();
    await loadProxies();
  } finally { btn.disabled = false; }
}

/* ---------------------------------------------------------------- cookies */
let cookiesMode = "import", exportedText = "";
function openCookies(ids, mode) {
  closeMenu();
  S.cookiesFor = ids;
  const one = S.profiles.find((p) => p.id === ids[0]);
  $("#cookies-title").textContent = ids.length > 1 ? `Cookies · ${ids.length} ${plural(ids.length, "профиль", "профиля", "профилей")}` : `Cookies · ${one?.name || ""}`;
  $("#cookies-tabs [data-ctab=export]").hidden = ids.length > 1;
  $("#cookies-overlay").hidden = false;
  cookiesTab(mode);
}
async function cookiesTab(mode) {
  cookiesMode = mode;
  $$("#cookies-tabs .tab").forEach((t) => t.classList.toggle("active", t.dataset.ctab === mode));
  const ta = $("#cookies-text");
  const imp = mode === "import";
  $("#cookies-file-btn").hidden = !imp; $("#cookies-apply").hidden = !imp;
  $("#cookies-copy").hidden = imp; $("#cookies-save").hidden = imp;
  ta.readOnly = !imp;
  if (imp) {
    ta.value = ""; ta.placeholder = '[{"domain": ".github.com", "name": "user_session", "value": "…", "path": "/"}]';
    $("#cookies-hint").innerHTML = "Вставьте cookies в формате <b>JSON</b> (EditThisCookie, Dolphin, Cookie-Editor) или <b>Netscape cookies.txt</b>. Если профиль запущен, cookies добавятся сразу, иначе при следующем запуске.";
    setTimeout(() => ta.focus(), 30);
  } else {
    ta.value = ""; $("#cookies-hint").innerHTML = `<span class="spinner"></span>`;
    const r = await call("export_cookies", S.cookiesFor[0]);
    if (!r.ok) { $("#cookies-hint").textContent = r.error; return; }
    exportedText = r.text; ta.value = r.text;
    $("#cookies-hint").textContent = r.count ? `Cookies: ${r.count}. Формат JSON совместим с EditThisCookie и Cookie-Editor.` : "Cookies пока нет: профиль ещё не запускался или сайты ничего не сохранили.";
  }
}
async function applyCookies() {
  const text = $("#cookies-text").value;
  if (!text.trim()) { toast("Вставьте cookies", "err"); return; }
  const r = await call("import_cookies", S.cookiesFor, text);
  if (!r.ok) { toast(r.error, "err"); return; }
  toast(r.live ? `Добавлено cookies: ${r.count}` : `Cookies (${r.count}) добавятся при следующем запуске`);
  closeOverlays();
}

/* ---------------------------------------------------------------- extensions */
async function loadExtensions() {
  S.extensions = await call("list_extensions");
  $("#cnt-ext").textContent = S.extensions.length;
  $("#ext-empty").hidden = S.extensions.length > 0;
  $("#ext-grid").innerHTML = S.extensions.map((e) => `
    <div class="ext-card ${e.enabled ? "" : "off"}" data-ext="${esc(e.id)}">
      <div class="ext-icon">${icon("puzzle")}</div>
      <div class="ext-body"><b title="${esc(e.name)}">${esc(e.name)}</b><small>v${esc(e.version)}</small><p>${esc(e.description) || "&nbsp;"}</p></div>
      <div class="ext-side">
        <span class="toggle" title="${e.enabled ? "Выключить" : "Включить"}"><input type="checkbox" data-ext-toggle ${e.enabled ? "checked" : ""}><i></i></span>
        <button class="icon-btn" data-ext-del title="Удалить">${icon("trash")}</button>
      </div>
    </div>`).join("");
}
async function addExtensions(files) {
  for (const f of files) {
    const r = await call("add_extension_data", f.name, await readFile(f, false));
    r.ok ? toast(`Расширение «${f.name}» добавлено`) : toast(`${f.name}: ${r.error}`, "err");
  }
  $("#ext-file").value = "";
  loadExtensions();
}

/* ---------------------------------------------------------------- events */
function bind() {
  $$(".nav-item").forEach((a) => a.addEventListener("click", () => showPage(a.dataset.page)));
  $("#btn-new").onclick = () => openDrawer(null);
  $("#btn-import-top").onclick = openImport;
  $("#btn-add-proxies").onclick = openImport;
  $("#btn-check-all-proxies").onclick = async () => { if (S.proxies.length) { await call("check_proxies", S.proxies.map((x) => x.id)); loadProxies(); } };
  $$("[data-action]").forEach((b) => b.addEventListener("click", () => (b.dataset.action === "new" ? openDrawer(null) : openImport())));
  $("#search").addEventListener("input", (e) => { S.search = e.target.value; renderProfiles(); });
  $("#filters").addEventListener("click", (e) => { const b = e.target.closest("[data-filter]"); if (b) { S.filter = b.dataset.filter; renderProfiles(); } });

  $("#profiles-body").addEventListener("click", (e) => {
    const tr = e.target.closest("tr[data-id]"); if (!tr) return;
    const id = tr.dataset.id;
    if (e.target.closest("[data-check]")) { e.target.checked ? S.selected.add(id) : S.selected.delete(id); renderProfiles(); return; }
    if (e.target.closest("[data-start]")) return menuAction("start", [id]);
    if (e.target.closest("[data-stop]")) return menuAction("stop", [id]);
    if (e.target.closest("[data-menu]")) { e.stopPropagation(); menuFor === id ? closeMenu() : openMenu(e.target.closest("[data-menu]"), id); return; }
    if (e.target.closest("[data-edit]")) return openDrawer(id);
    if (e.target.closest("[data-pin]")) return menuAction("pin", [id]);
  });
  $$("#profiles-table th[data-sort]").forEach((th) => th.addEventListener("click", () => {
    const k = th.dataset.sort;
    if (S.sort.key !== k) S.sort = { key: k, dir: 1 }; else if (S.sort.dir === 1) S.sort.dir = -1; else S.sort = { key: "", dir: 1 };
    renderProfiles();
  }));
  $("#btn-stop-all").onclick = async () => { await call("stop_all"); toast("Останавливаю все профили", "info"); };
  $("#btn-data-dir").onclick = () => call("open_data_dir");
  $("#setup-retry").onclick = () => call("retry_setup");
  $("#colors").addEventListener("click", (e) => { const b = e.target.closest("[data-color]"); if (b) setColor(b.dataset.color); });
  // import modal
  $("#import-tabs").addEventListener("click", (e) => { const t = e.target.closest("[data-itab]"); if (t) importTab(t.dataset.itab); });
  $("#profile-file").addEventListener("change", (e) => importProfileFile(e.target.files[0]));
  // cookies
  $("#cookies-tabs").addEventListener("click", (e) => { const t = e.target.closest("[data-ctab]"); if (t) cookiesTab(t.dataset.ctab); });
  $("#cookies-apply").onclick = applyCookies;
  $("#cookies-file").addEventListener("change", async (e) => { const f = e.target.files[0]; if (f) $("#cookies-text").value = await readFile(f, true); e.target.value = ""; });
  $("#cookies-copy").onclick = async () => { if (await copyText(exportedText)) toast("Cookies скопированы"); };
  $("#cookies-save").onclick = async () => {
    const one = S.profiles.find((p) => p.id === S.cookiesFor[0]);
    const r = await call("save_text", `cookies-${(one?.name || "profile").replace(/[^\wа-яё -]/gi, "_")}.json`, exportedText);
    if (!r.ok) toast(r.error, "err"); else if (!r.cancelled) toast(`Сохранено: ${r.path}`);
  };
  // extensions
  $("#ext-file").addEventListener("change", (e) => addExtensions([...e.target.files]));
  $("#btn-ext-folder").onclick = () => call("open_extensions_dir");
  $("#ext-grid").addEventListener("click", async (e) => {
    const card = e.target.closest("[data-ext]"); if (!card) return;
    const id = card.dataset.ext;
    if (e.target.closest("[data-ext-toggle]")) { await call("toggle_extension", id); return loadExtensions(); }
    if (e.target.closest("[data-ext-del]") && await confirmBox("Удалить расширение?", "Оно перестанет подключаться к профилям.")) { await call("remove_extension", id); loadExtensions(); }
  });
  $("#profiles-body").addEventListener("dblclick", (e) => {
    const tr = e.target.closest("tr[data-id]");
    if (tr && !e.target.closest("button, label, .pname-title")) { const p = S.profiles.find((x) => x.id === tr.dataset.id); menuAction(p?.running ? "stop" : "start", [tr.dataset.id]); }
  });
  $("#check-all").addEventListener("change", (e) => {
    filteredProfiles().forEach((p) => (e.target.checked ? S.selected.add(p.id) : S.selected.delete(p.id)));
    renderProfiles();
  });
  $("#row-menu").addEventListener("click", (e) => { const b = e.target.closest("[data-m]"); if (b) { const id = menuFor; closeMenu(); menuAction(b.dataset.m, [id]); } });
  document.addEventListener("click", (e) => { if (!e.target.closest("#row-menu") && !e.target.closest("[data-menu]")) closeMenu(); });
  window.addEventListener("resize", closeMenu);
  $(".table-card").addEventListener("scroll", closeMenu);

  $("#bulkbar").addEventListener("click", async (e) => {
    if (e.target.closest("#bulk-clear")) { S.selected.clear(); S.selectedPx.clear(); renderProfiles(); if (S.page === "proxies") loadProxies(); return; }
    const b = e.target.closest("[data-bulk]"); if (!b) return;
    const a = b.dataset.bulk;
    if (a === "pxcheck") { await call("check_proxies", [...S.selectedPx]); return loadProxies(); }
    if (a === "pxdelete") {
      if (await confirmBox(`Удалить ${S.selectedPx.size} ${plural(S.selectedPx.size, "прокси", "прокси", "прокси")} из списка?`, "Профили, которые их используют, сохранят свои настройки.")) {
        await call("delete_proxies", [...S.selectedPx]); S.selectedPx.clear(); loadProxies();
      }
      return;
    }
    if (a === "cookies") return openCookies([...S.selected], "import");
    menuAction(a, [...S.selected]);
  });

  // drawer
  $("#drawer-tabs").addEventListener("click", (e) => { const t = e.target.closest("[data-tab]"); if (t) switchTab(t.dataset.tab); });
  $("#proxy-mode").addEventListener("click", (e) => { const b = e.target.closest("[data-mode]"); if (b) setProxyMode(b.dataset.mode); });
  $("#proxy-type").addEventListener("click", (e) => { const b = e.target.closest("[data-type]"); if (b) { S.form.proxyType = b.dataset.type; setSeg($("#proxy-type"), "type", b.dataset.type); } });
  $("#os-cards").addEventListener("click", (e) => { const b = e.target.closest("[data-os]"); if (b) setOs(b.dataset.os); });
  $("#btn-test-proxy").onclick = testProxy;
  $("#btn-save").onclick = saveProfile;
  $("#btn-regen").onclick = async () => { if (S.editing) { await call("regenerate_fingerprints", [S.editing]); toast("Новый отпечаток сгенерирован"); renderFp(); } };
  $("#profile-form").addEventListener("submit", (e) => { e.preventDefault(); saveProfile(); });

  // import
  $("#import-type").addEventListener("click", (e) => { const b = e.target.closest("[data-type]"); if (b) { importType = b.dataset.type; setSeg($("#import-type"), "type", importType); } });
  $("#import-create").addEventListener("change", (e) => { $("#import-prefix-row").hidden = !e.target.checked; });
  $("#btn-import").onclick = doImport;

  // proxies table
  $("#proxies-body").addEventListener("click", async (e) => {
    const tr = e.target.closest("tr[data-pid]"); if (!tr) return;
    const id = tr.dataset.pid;
    if (e.target.closest("[data-pcheck]")) { e.target.checked ? S.selectedPx.add(id) : S.selectedPx.delete(id); return loadProxies(); }
    if (e.target.closest("[data-pxcheck]")) { await call("check_proxies", [id]); return loadProxies(); }
    if (e.target.closest("[data-pxdel]")) {
      if (await confirmBox("Удалить прокси из списка?", "Профили, которые его используют, сохранят свои настройки.")) { await call("delete_proxies", [id]); loadProxies(); }
    }
  });
  $("#check-all-px").addEventListener("change", (e) => { S.proxies.forEach((x) => (e.target.checked ? S.selectedPx.add(x.id) : S.selectedPx.delete(x.id))); loadProxies(); });

  // overlays close
  $$(".overlay").forEach((o) => {
    if (o.id === "confirm-overlay") return;
    o.addEventListener("mousedown", (e) => { if (e.target === o) closeOverlays(); });
    $$("[data-close]", o).forEach((b) => b.addEventListener("click", closeOverlays));
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closeMenu(); if (!$("#confirm-overlay").hidden) $("#confirm-overlay").click(); else closeOverlays(); }
    if (e.key === "Enter" && e.ctrlKey && !$("#drawer-overlay").hidden) saveProfile();
    if ((e.ctrlKey && e.key.toLowerCase() === "n") && $("#drawer-overlay").hidden) { e.preventDefault(); openDrawer(null); }
    if ((e.ctrlKey && e.key.toLowerCase() === "f")) { e.preventDefault(); showPage("profiles"); $("#search").focus(); }
  });
}

/* ---------------------------------------------------------------- boot */
async function boot() {
  api = window.pywebview.api;
  const info = await call("app_info");
  $("#version").textContent = `v${info.version}`;
  S.colors = info.colors;
  $("#btn-data-dir").title = info.data_dir;
  renderSetup(await call("setup_status"));
  await loadProfiles();
  S.proxies = await call("list_proxies");
  $("#cnt-proxies").textContent = S.proxies.length;
  call("list_extensions").then((x) => { $("#cnt-ext").textContent = x.length; });
  const loop = async () => { await pollState(); setTimeout(loop, document.hidden ? 4000 : 1000); };
  loop();
}
hydrateIcons();
bind();
if (window.pywebview?.api) boot(); else window.addEventListener("pywebviewready", boot, { once: true });
