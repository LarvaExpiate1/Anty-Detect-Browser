"use strict";
/* ---------------------------------------------------------------- icons */
const ICONS = {
  chart: '<path d="M3 3v18h18"/><path d="M8 17v-5"/><path d="M13 17V8"/><path d="M18 17v-3"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
  command: '<path d="M18 3a3 3 0 0 0-3 3v12a3 3 0 0 0 3 3 3 3 0 0 0 3-3 3 3 0 0 0-3-3H6a3 3 0 0 0-3 3 3 3 0 0 0 3 3 3 3 0 0 0 3-3V6a3 3 0 0 0-3-3 3 3 0 0 0-3 3 3 3 0 0 0 3 3h12a3 3 0 0 0 3-3 3 3 0 0 0-3-3z"/>',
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
  settings: '<path d="M12.2 2h-.4a2 2 0 0 0-2 2v.2a2 2 0 0 1-1 1.7l-.4.3a2 2 0 0 1-2 0l-.2-.1a2 2 0 0 0-2.7.7l-.2.4a2 2 0 0 0 .7 2.7l.2.1a2 2 0 0 1 1 1.7v.6a2 2 0 0 1-1 1.7l-.2.1a2 2 0 0 0-.7 2.7l.2.4a2 2 0 0 0 2.7.7l.2-.1a2 2 0 0 1 2 0l.4.3a2 2 0 0 1 1 1.7v.2a2 2 0 0 0 2 2h.4a2 2 0 0 0 2-2v-.2a2 2 0 0 1 1-1.7l.4-.3a2 2 0 0 1 2 0l.2.1a2 2 0 0 0 2.7-.7l.2-.4a2 2 0 0 0-.7-2.7l-.2-.1a2 2 0 0 1-1-1.7v-.6a2 2 0 0 1 1-1.7l.2-.1a2 2 0 0 0 .7-2.7l-.2-.4a2 2 0 0 0-2.7-.7l-.2.1a2 2 0 0 1-2 0l-.4-.3a2 2 0 0 1-1-1.7V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
  code: '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
  file: '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5z"/><path d="M14 2v6h6"/><path d="M16 13H8M16 17H8M10 9H8"/>',
  scan: '<path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/>',
  workflow: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><path d="M10 6.5h4a3 3 0 0 1 3 3V14"/>',
  record: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4" fill="currentColor"/>',
  pointer: '<path d="m4 4 7 17 2.5-7.5L21 11z"/>',
  up: '<path d="m18 15-6-6-6 6"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  chevrons: '<path d="m7 13 5 5 5-5"/><path d="m7 6 5 5 5-5"/>',
  help: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
  corner: '<path d="M9 10 4 15l5 5"/><path d="M20 4v7a4 4 0 0 1-4 4H4"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  tag: '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8z"/><circle cx="7" cy="7" r="1.5"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
  sync: '<path d="M21 12a9 9 0 0 0-15-6.7L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 15 6.7l3-2.7"/><path d="M16 16h5v5"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  cascade: '<rect x="2" y="2" width="13" height="10" rx="1.5"/><rect x="6" y="7" width="13" height="10" rx="1.5"/><rect x="10" y="12" width="12" height="10" rx="1.5"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
  flame: '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.07-2.14-.22-4.05 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.15.43-2.29 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  terminal: '<path d="m4 17 6-6-6-6"/><path d="M12 19h8"/>',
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
const PLURAL_EN = { "ведомый": ["follower", "followers"], "вкладка": ["tab", "tabs"], "действие": ["action", "actions"], "день": ["day", "days"],
  "запуск": ["launch", "launches"], "минуту": ["minute", "minutes"], "прокси": ["proxy", "proxies"], "профиль": ["profile", "profiles"],
  "час": ["hour", "hours"], "шаг": ["step", "steps"], "ядро": ["core", "cores"], "строка": ["row", "rows"], "колонка": ["column", "columns"] };
const plural = (n, a, b, c) => {
  if (window.I18N && I18N.lang === "en" && PLURAL_EN[a]) return PLURAL_EN[a][n === 1 ? 0 : 1];
  const m10 = n % 10, m100 = n % 100; return m10 === 1 && m100 !== 11 ? a : m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20) ? b : c;
};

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
  fields: [],
  templates: [],
  profiles: [],
  proxies: [],
  sources: [],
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
  folder: null,          // null = all profiles, "" = without folder, "name" = folder
  native: false,
  settings: null,
  updateHidden: false,
  fpDefaults: {},
  gpuCache: {},
  lastBackupMsg: "",
  locked: false,
  statuses: [],
  theme: "dark",
};

/* ---------------------------------------------------------------- navigation */
function showPage(page) {
  S.page = page;
  $$(".nav-item").forEach((a) => a.classList.toggle("active", a.dataset.page === page));
  $("#page-profiles").hidden = page !== "profiles";
  $("#page-proxies").hidden = page !== "proxies";
  $("#page-extensions").hidden = page !== "extensions";
  $("#page-settings").hidden = page !== "settings";
  $("#page-scenarios").hidden = page !== "scenarios";
  $("#page-dash").hidden = page !== "dash";
  if (page === "dash") loadDash();
  if (page === "scenarios") loadScenarios();
  closeMenu();
  if (page === "proxies") loadProxies();
  if (page === "extensions") loadExtensions();
  if (page === "settings") loadSettings();
  if (page !== "profiles") { S.folder = null; renderFolders(); }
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
    if (S.folder !== null && (p.folder || "") !== S.folder) return false;
    if (S.filter === "running" && !p.running) return false;
    if (S.filter === "noproxy" && p.proxy) return false;
    if (S.filter === "error" && p.state !== "error") return false;
    if (S.filter === "queued" && p.state !== "queued") return false;
    if (S.filter.startsWith("st:") && (p.status || "") !== S.filter.slice(3)) return false;
    if (S.filter.startsWith("tag:") && !p.tags.includes(S.filter.slice(4))) return false;
    if (!q) return true;
    if (/^[#№]\d+$/.test(q)) return String(p.num) === q.slice(1);
    if (/^\d+$/.test(q) && String(p.num) === q) return true;
    const hay = [p.name, p.notes, p.folder, p.status, p.login, p.proxy_info?.host, p.last_ip, p.last_country, ...p.tags,
      ...Object.values(p.fields || {})].join(" ").toLowerCase();
    return hay.includes(q);
  }).sort((a, b) => {
    if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
    const { key, dir } = S.sort;
    if (!key) return 0;
    const ORDER = { running: 0, starting: 1, queued: 2, checking: 3, error: 4, idle: 5 };
    if (key.startsWith("f:")) {
      const fid = key.slice(2), f = S.fields.find((x) => x.id === fid), get = (p) => (p.fields || {})[fid] ?? "";
      const va = get(a), vb = get(b);
      if (va === "" || vb === "") return va === vb ? 0 : va === "" ? 1 : -1;  // empty ones last
      if (f && f.type === "number") return (Number(va) - Number(vb)) * dir;
      return va.localeCompare(vb, "ru", { numeric: true }) * dir;
    }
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
  const queued = S.profiles.filter((p) => p.state === "queued").length;
  if (queued) items.push(["queued", "В очереди", queued]);
  for (const s of S.statuses) { const n = S.profiles.filter((p) => p.status === s.name).length; if (n) items.push([`st:${s.name}`, s.name, n, s.color]); }
  for (const t of tags) items.push([`tag:${t}`, `# ${t}`, S.profiles.filter((p) => p.tags.includes(t)).length]);
  if (!items.some(([k]) => k === S.filter)) S.filter = "all";
  $("#filters").innerHTML = items.map(([k, label, n, color]) =>
    `<button class="chip-filter ${S.filter === k ? "active" : ""}" data-filter="${esc(k)}">${color ? `<span class="sdot" style="background:${color}"></span>` : ""}${esc(label)}<span class="n">${n}</span></button>`).join("");
}

function statusChip(p) {
  const labels = { running: "Запущен", starting: "Запуск…", checking: "Проверка…", idle: "Остановлен", error: "Ошибка", queued: "В очереди" };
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

function renderFolders() {
  const names = [...new Set(S.profiles.map((p) => p.folder).filter(Boolean))].sort((a, b) => a.localeCompare(b, "ru"));
  if (S.folder && !names.includes(S.folder)) S.folder = null;
  $("#folder-list").innerHTML = names.map((n) => `<option value="${esc(n)}">`).join("");
  const box = $("#folders");
  if (!names.length) { box.innerHTML = ""; return; }
  const none = S.profiles.filter((p) => !p.folder).length;
  const item = (key, label, n, editable) => `<a class="folder-item ${S.folder === key && S.page === "profiles" ? "active" : ""}" data-folder="${esc(key)}" title="${esc(label)}">
      ${icon("folder")}<span class="fname"${editable ? ' translate="no"' : ""}>${esc(label)}</span>${editable ? `<button class="fedit" data-frename title="Переименовать">${icon("edit")}</button>` : ""}<span class="nav-count">${n}</span></a>`;
  box.innerHTML = names.map((n) => item(n, n, S.profiles.filter((p) => p.folder === n).length, true)).join("")
    + (none ? item("", "Без папки", none, false) : "");
}

function renderProfiles() {
  renderFolders();
  renderFilters();
  const list = filteredProfiles();
  $("#cnt-profiles").textContent = S.profiles.length;
  $("#cnt-running").textContent = S.profiles.filter((p) => p.running).length;
  $("#profiles-empty").hidden = S.profiles.length > 0;
  $("#profiles-table").hidden = S.profiles.length === 0;
  const tf = S.fields.filter((f) => f.table);
  $("#profiles-table").classList.toggle("has-cf", tf.length > 0);
  const head = $("#profiles-table thead tr");
  $$("th.col-cf", head).forEach((th) => th.remove());
  const notesTh = $("th.col-notes", head);
  for (const f of tf) notesTh.insertAdjacentHTML("beforebegin", `<th class="sortable col-cf" data-sort="f:${f.id}" translate="no">${esc(f.name)}</th>`);
  $("#profiles-body").innerHTML = list.map((p) => `
    <tr data-id="${p.id}" class="${S.selected.has(p.id) ? "selected" : ""}">
      <td><label class="check"><input type="checkbox" data-check ${S.selected.has(p.id) ? "checked" : ""}><span></span></label></td>
      <td><div class="pname">
        <div class="os-badge ${p.color ? "colored" : ""}" title="${OS_NAME[p.os] || p.os}" style="${p.color ? `color:${p.color};border-color:${p.color}66;background:${p.color}1f` : ""}">${icon(OS_ICON[p.os] || "globe")}</div>
        <div><div class="pname-title-row"><span class="pnum" title="Номер профиля: по нему можно искать и управлять из Telegram">#${p.num}</span><span class="pname-title" data-edit translate="no">${esc(p.name)}</span>
          <button class="star ${p.pinned ? "on" : ""}" data-pin title="${p.pinned ? "Открепить" : "Закрепить сверху"}">${icon("star")}</button>
          ${p.has_totp ? `<button class="star totp-btn" data-totp title="Скопировать код 2FA">${icon("shield")}</button>` : ""}
          ${p.engine === "chromium" ? `<span class="eng-chip" title="Движок Chromium: ваш Chrome или Edge">Chromium</span>` : ""}
          ${statusBadge(p)}</div>
        ${p.tags.length ? `<div class="tags">${p.tags.map((t) => `<span class="tag" style="${tagStyle(t)}" translate="no">${esc(t)}</span>`).join("")}</div>` : ""}</div></div></td>
      <td>${statusChip(p)}</td>
      <td>${proxyCell(p)}</td>
      <td class="launch-cell">${p.last_launch ? `${esc(ago(p.last_launch))}<small>${p.launches} ${plural(p.launches, "запуск", "запуска", "запусков")}${p.tabs ? ` · ${p.tabs} ${plural(p.tabs, "вкладка", "вкладки", "вкладок")}` : ""}</small>` : '<span class="faint">ещё не запускался</span>'}</td>
      ${tf.map((f) => `<td class="col-cf"><div class="cf-cell" translate="no" title="${esc((p.fields || {})[f.id] || "")}">${cfShow(f, (p.fields || {})[f.id])}</div></td>`).join("")}
      <td class="col-notes"><div class="notes-cell" translate="no" title="${esc(p.notes)}">${esc(p.notes) || '<span class="faint">—</span>'}</div></td>
      <td class="actions">
        ${p.running || p.state === "queued" ? `<button class="btn btn-sm btn-stop" data-stop>${icon("stop")}${p.state === "queued" ? "Отмена" : "Стоп"}</button>`
                    : `<button class="btn btn-sm btn-start" data-start>${icon("play")}Запустить</button>`}
        <button class="icon-btn" data-menu title="Ещё">${icon("more")}</button>
      </td>
    </tr>`).join("") || (S.profiles.length ? `<tr><td colspan="${7 + tf.length}" class="muted" style="text-align:center;padding:40px">Ничего не найдено</td></tr>` : "");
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
    if (res.locked) { if (!S.locked) showLock(true); return; }
    renderSetup(res.setup);
    renderUpdate(res.update);
    if (res.backup?.message && res.backup.message !== S.lastBackupMsg) {
      S.lastBackupMsg = res.backup.message;
      if (!res.backup.busy) { toast(res.backup.message, res.backup.message.startsWith("Ошибка") ? "err" : "ok"); if (S.page === "settings") loadSettings(); }
    }
    const bk = res.bulk || {};
    $("#bulk-banner").hidden = !bk.busy;
    if (bk.busy) $("#bulk-text").textContent = bk.message;
    if (bk.message && bk.message !== S.lastBulkMsg) {
      S.lastBulkMsg = bk.message;
      if (!bk.busy) { toast(bk.message, bk.message.startsWith("Ошибка") ? "err" : "ok"); loadProfiles(); }
      else if (bk.done && bk.done % 5 === 0) loadProfiles();
    }
    renderSync(res.sync || {});
    renderRecord(res.record || {});
    if (S.page === "settings" && res.cloud) renderCloudState(res.cloud);
    if (res.cloud && S.cloudBusy && !res.cloud.busy) { if (!res.cloud.error) loadProfiles(); }
    S.cloudBusy = res.cloud?.busy;
    if (S.page === "settings") { $("#backup-state").textContent = res.backup?.busy ? res.backup.message : ""; $("#backup-now").disabled = !!res.backup?.busy; }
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
    <button data-m="checkfp">${icon("scan")}Проверить отпечаток</button>
    <button data-m="script">${icon("workflow")}Сценарий или скрипт…</button>
    ${p.running ? `<button data-m="record">${icon("record")}Записать сценарий</button>` : ""}
    <button data-m="warmup">${icon("flame")}Прогреть cookies</button>
    <button data-m="folder_move">${icon("folder")}В папку…</button>
    <button data-m="status">${icon("tag")}Статус…</button>
    <button data-m="journal">${icon("file")}Журнал</button>
    ${p.login ? `<button data-m="copylogin">${icon("copy")}Копировать логин</button>` : ""}
    ${p.password ? `<button data-m="copypass">${icon("key")}Копировать пароль</button>` : ""}
    ${p.has_totp ? `<button data-m="totp">${icon("shield")}Копировать код 2FA</button>` : ""}
    ${p.change_ip_url ? `<button data-m="changeip">${icon("shuffle")}Сменить IP</button>` : ""}
    <button data-m="cookies">${icon("cookie")}Cookies: импорт / экспорт</button>
    <button data-m="regen">${icon("refresh")}Новый отпечаток</button>
    <button data-m="template">${icon("layers")}Сохранить как шаблон…</button>
    ${p.tabs ? `<button data-m="cleartabs">${icon("x")}Забыть вкладки (${p.tabs})</button>` : ""}
    <hr>
    <button data-m="export">${icon("archive")}Экспорт профиля в файл</button>
    <button data-m="copyproxy" ${p.proxy ? "" : "hidden"}>${icon("copy")}Копировать прокси</button>
    <button data-m="folder">${icon("folder")}Открыть папку профиля</button>
    <hr><button data-m="delete" class="danger">${icon("trash")}Удалить</button>`;
  if (S.operator) {
    $$("button[data-m]", m).forEach((b) => { if (!OP_MENU.has(b.dataset.m)) b.remove(); });
    $$("hr", m).forEach((h) => h.remove());
  }
  m.hidden = false;
  const r = btn.getBoundingClientRect(), mh = m.offsetHeight, mw = m.offsetWidth;
  m.style.left = `${Math.max(8, r.right - mw)}px`;
  const below = r.bottom + 6, above = r.top - mh - 6;
  m.style.top = `${below + mh <= innerHeight - 8 ? below : above >= 8 ? above : Math.max(8, innerHeight - mh - 8)}px`;
}
function closeMenu() { $("#row-menu").hidden = true; menuFor = null; }

async function menuAction(action, ids) {
  const one = S.profiles.find((p) => p.id === ids[0]);
  switch (action) {
    case "edit": openDrawer(ids[0]); break;
    case "journal": openDrawer(ids[0], "journal"); break;
    case "record": { const r = await call("record_start", ids[0]); if (!r.ok) toast(r.error, "err"); else toast("Запись началась: действуйте в окне профиля", "info"); break; }
    case "copylogin": if (await copyText(one.login)) toast("Логин скопирован"); break;
    case "copypass": if (await copyText(one.password)) toast("Пароль скопирован"); break;
    case "totp": copyTotp(ids[0]); break;
    case "bedit": openBulkEdit(ids); break;
    case "template": {
      const name = await promptBox("Сохранить как шаблон", "Сохранятся настройки, параметры отпечатка, папка, теги и статус. Аккаунт, прокси и свои поля не сохраняются. Шаблон с таким же названием заменится.", one?.folder || one?.name || "");
      if (!name) break;
      const r = await call("template_from_profile", ids[0], name);
      if (!r.ok) { toast(r.error, "err"); break; }
      await loadMeta(); toast(r.replaced ? `Шаблон «${name}» обновлён` : `Шаблон «${name}» сохранён`);
      break;
    }
    case "start": {
      const r = await call("launch", ids);
      if (!r.ok) { toast(r.error, "info"); break; }
      if (r.count) toast(ids.length > 1 ? `Запускаю ${r.count} ${plural(r.count, "профиль", "профиля", "профилей")}` : `Запускаю «${one?.name}»`, "info");
      break;
    }
    case "stop": await call("stop", ids); break;
    case "clone": await call("clone_profiles", ids); toast(ids.length > 1 ? "Профили клонированы" : "Профиль клонирован"); await loadProfiles(); break;
    case "check": await call("check_profiles", ids); break;
    case "checkfp": openFpReport(ids[0]); break;
    case "script": openScripts(ids); break;
    case "warmup": {
      const r = await call("warmup_profiles", ids);
      if (!r.ok) toast(r.error, "err"); else toast(`Прогрев: ${ids.length} ${plural(ids.length, "профиль", "профиля", "профилей")}. Ход виден в статусе`, "info");
      break;
    }
    case "folder_move": {
      const cur = ids.length === 1 ? (one?.folder || "") : "";
      const name = await promptBox("В папку", ids.length > 1 ? `Профилей: ${ids.length}. Пустое поле: убрать из папки` : "Пустое поле: убрать из папки", cur);
      if (name === null) break;
      await call("set_folder", ids, name);
      toast(name ? `Перемещено в «${name}»` : "Убрано из папки");
      await loadProfiles();
      break;
    }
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
      const days = S.settings?.trash_days || 7;
      if (await confirmBox(`Удалить ${names}?`, `Профили попадут в корзину и удалятся насовсем через ${days} ${plural(days, "день", "дня", "дней")}. Восстановить: Настройки → Корзина. Запущенные профили пропускаются.`)) {
        const r = await call("delete_profiles", ids);
        ids.forEach((id) => S.selected.delete(id));
        toast(`В корзине: ${r.count}`);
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
       <button class="btn btn-sm btn-ghost" data-bulk="script">${icon("workflow")}Сценарий</button>
       <button class="btn btn-sm btn-ghost" data-bulk="warmup">${icon("flame")}Прогрев</button>
       <button class="btn btn-sm btn-ghost" data-bulk="bedit">${icon("edit")}Изменить</button>
       <button class="btn btn-sm btn-ghost" data-bulk="status">${icon("tag")}Статус</button>
       <button class="btn btn-sm btn-ghost" data-bulk="folder_move">${icon("folder")}В папку</button>
       <button class="btn btn-sm btn-ghost" data-bulk="clone">${icon("copy")}Клонировать</button>
       <button class="btn btn-sm btn-ghost" data-bulk="regen">${icon("refresh")}Отпечаток</button>
       <button class="btn btn-sm btn-stop" style="min-width:0" data-bulk="delete">${icon("trash")}Удалить</button>`.replace(S.operator ? /<button[^>]*data-bulk="(bedit|folder_move|clone|regen|delete|cookies)"[\s\S]*?<\/button>/g : /$^/, "")
    : `<button class="btn btn-sm btn-ghost" data-bulk="pxcheck">${icon("activity")}Проверить</button>
       <button class="btn btn-sm btn-ghost" data-bulk="pxrent">${icon("calendar")}Аренда</button>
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
function setOs(os) { S.form.os = os; setSeg($("#os-cards"), "os", os); renderFp(); loadGpus(); renderEngine(); }

/* ---- fingerprint parameters (tab "Параметры") */
async function loadGpus() {
  const os = S.form.os;
  const list = S.gpuCache[os] || await call("list_gpus", os);
  if (list.length) S.gpuCache[os] = list;
  if (S.form.os !== os) return;
  const sel = $("[data-fpv=gpu]");
  sel.innerHTML = list.length ? list.map((g) => `<option value="${esc(g.value)}">${esc(g.vendor)} · ${esc(g.renderer)}</option>`).join("")
    : `<option value="">Список появится, когда браузер будет готов</option>`;
  const fp = S.form.fp;
  if (fp.gpu && !list.some((g) => g.value === fp.gpu)) { fp.gpu = ""; if (fp.webgl_info === "manual") fp.webgl_info = "auto"; }
  if (!fp.gpu && list.length) fp.gpu = list[0].value;
  renderParams();
}
function renderParams() {
  const fp = S.form.fp, pane = $("[data-pane=params]");
  $$("[data-fp]", pane).forEach((g) => setSeg(g, "v", String(fp[g.dataset.fp])));
  $$("[data-fpv]", pane).forEach((el) => { if (document.activeElement !== el) el.value = fp[el.dataset.fpv] ?? ""; });
  $$("[data-fpb]", pane).forEach((el) => { el.checked = !!fp[el.dataset.fpb]; });
  $$("[data-show]", pane).forEach((el) => { const [k, v] = el.dataset.show.split(":"); el.hidden = String(fp[k]) !== v; });
}
function collectFp() {
  const fp = { ...S.form.fp };
  $$("[data-pane=params] [data-fpv]").forEach((el) => { fp[el.dataset.fpv] = el.value; });
  $$("[data-pane=params] [data-fpb]").forEach((el) => { fp[el.dataset.fpb] = el.checked; });
  return fp;
}

async function renderFp() {
  const card = $("#fp-card");
  const p = S.profiles.find((x) => x.id === S.editing);
  if (!p) {
    if (S.form.engine === "chromium") { card.innerHTML = `<div class="fp-empty">Экран, видеокарта, ядра и память для Chromium будут выбраны при сохранении и не будут меняться между запусками.</div>`; $("#btn-regen").hidden = true; return; }
    card.innerHTML = `<div class="fp-empty">Уникальный отпечаток для ${OS_NAME[S.form.os]} будет сгенерирован при сохранении: User-Agent, экран, видеокарта (WebGL), ядра процессора, память, шрифты, голоса и медиаустройства. Он не будет меняться между запусками.</div>`;
    $("#btn-regen").hidden = true;
    return;
  }
  $("#btn-regen").hidden = false;
  if (S.form.engine === "chromium") {
    if (p.engine !== "chromium" || S.form.os !== p.os) {
      card.innerHTML = `<div class="fp-empty">Экран, видеокарта, ядра и память для Chromium будут выбраны при сохранении и не будут меняться между запусками.</div>`;
      $("#btn-regen").hidden = true;
      return;
    }
    $("#btn-regen").hidden = true;
    const c = await call("chromium_fingerprint", p.id);
    if (!c.ok) { card.innerHTML = `<div class="fp-empty">${esc(c.error)}</div>`; return; }
    card.innerHTML = [["User-Agent", c.userAgent], ["Платформа", c.platform], ["Экран", c.screen],
      ["Процессор", `${c.cores} ${plural(c.cores, "ядро", "ядра", "ядер")}`], ["Память", `${c.memory} ГБ`], ["Видеокарта", c.gpu]]
      .filter(([, v]) => v).map(([k, v]) => `<div class="fp-row"><span class="k">${k}</span><span class="v">${esc(v)}</span></div>`).join("");
    return;
  }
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

async function openDrawer(id = null, tab = "main", preset = null) {
  closeMenu();
  if (S.operator) { if (!id) { toast("Режим оператора: создавать профили может администратор", "info"); return; } tab = "journal"; }
  S.editing = id;
  const p = S.profiles.find((x) => x.id === id) || { name: "", tags: [], folder: S.folder || "", start_url: "", notes: "", locale: "", geoip: true, block_webrtc: false,
    block_images: false, os: "windows", proxy: "", change_ip_url: "", color: "", restore_tabs: true, use_extensions: true, economy: false, tabs: 0, fields: {},
    ...(preset || {}) };
  $("#tpl-row").hidden = !!id || !S.templates.length;
  if (!id) $("#f-template").innerHTML = `<option value="">Без шаблона</option>` + S.templates.map((t) => `<option value="${t.id}" translate="no">${esc(t.name)}</option>`).join("");
  if (!id && !preset) $("#f-template").value = "";
  renderCfInputs(p.fields || {});
  if (id && p.running) toast("Профиль запущен: можно менять название, теги и заметку", "info");
  $("#drawer-title").textContent = id ? "Редактирование профиля" : "Новый профиль";
  const f = $("#profile-form");
  f.name.value = p.name; f.tags.value = p.tags.join(", "); f.folder.value = p.folder || ""; f.start_url.value = p.start_url; f.notes.value = p.notes;
  f.locale.value = p.locale; f.geoip.checked = p.geoip; f.block_webrtc.checked = p.block_webrtc; f.block_images.checked = p.block_images;
  f.change_ip_url.value = p.change_ip_url || ""; f.restore_tabs.checked = p.restore_tabs; f.use_extensions.checked = p.use_extensions; f.economy.checked = p.economy;
  f.login.value = p.login || ""; f.password.value = p.password || ""; f.password.type = "password"; f.totp.value = p.totp || "";
  f.cookies.value = ""; $("#ck-info").textContent = id ? "Вставленные cookies добавятся к уже сохранённым" : "";
  fillStatusSelect($("#f-status"), p.status || "");
  $("#tab-journal").hidden = !id;
  if (id) loadJournal(id);
  loadExtra(id);
  startTotp();
  $("#tabs-info").textContent = p.tabs ? `(сейчас сохранено: ${p.tabs})` : "";
  setColor(p.color || "");
  S.form.fp = { ...S.fpDefaults, ...(p.fp || {}) };
  renderParams();
  S.proxies = await call("list_proxies");
  $("#cnt-proxies").textContent = S.proxies.length;
  renderRentSummary();
  const sel = $("#proxy-select");
  sel.innerHTML = S.proxies.length
    ? S.proxies.map((x) => `<option value="${esc(x.url)}">${esc(x.scheme.toUpperCase())} · ${esc(x.host)}:${x.port}${x.country ? ` · ${esc(x.country)}` : ""}${x.auth ? " 🔑" : ""}</option>`).join("")
    : `<option value="">Список прокси пуст</option>`;
  $("#proxy-input").value = "";
  S.form.proxyType = "http"; setSeg($("#proxy-type"), "type", "http");
  if (!p.proxy) setProxyMode("none");
  else if (S.proxies.some((x) => x.url === p.proxy)) { setProxyMode("saved"); sel.value = p.proxy; }
  else { setProxyMode("new"); $("#proxy-input").value = p.proxy; }
  fillRotation(p);
  switchTab(tab);
  S.form.engine = p.engine || "camoufox";
  setOs(p.os);
  $("#drawer-overlay").hidden = false;
  setTimeout(() => f.name.focus(), 50);
}
function closeOverlays() { $$(".overlay").forEach((o) => { if (o.id !== "confirm-overlay" && o.id !== "prompt-overlay") o.hidden = true; }); }

function currentProxy() {
  if (S.form.proxyMode === "saved") return { proxy: $("#proxy-select").value, proxy_type: "http" };
  if (S.form.proxyMode === "new") return { proxy: $("#proxy-input").value.trim(), proxy_type: S.form.proxyType };
  return { proxy: "", proxy_type: "http" };
}

function formData() {
  const f = $("#profile-form");
  return {
    name: f.name.value, tags: f.tags.value, folder: f.folder.value.trim(), start_url: f.start_url.value.trim(), notes: f.notes.value,
    locale: f.locale.value.trim(), geoip: f.geoip.checked, block_webrtc: f.block_webrtc.checked,
    block_images: f.block_images.checked, os: S.form.os, ...currentProxy(),
    change_ip_url: S.form.proxyMode === "none" ? "" : f.change_ip_url.value.trim(), color: S.form.color,
    restore_tabs: f.restore_tabs.checked, use_extensions: f.use_extensions.checked, economy: f.economy.checked,
    fp: collectFp(), status: f.status.value, login: f.login.value.trim(), password: f.password.value, totp: f.totp.value.trim(),
    fields: collectCf(), ...rotationData(), engine: S.form.engine || "camoufox",
    ...(f.cookies.value.trim() ? { cookies: f.cookies.value.trim() } : {}),
  };
}
async function saveProfile() {
  const f = $("#profile-form");
  const data = formData();
  if (!data.name.trim()) { switchTab("main"); f.name.focus(); toast("Введите название профиля", "err"); return; }
  if (S.form.proxyMode !== "none" && !data.proxy && !data.rotation) { switchTab("proxy"); toast("Укажите прокси", "err"); return; }
  const btn = $("#btn-save");
  btn.disabled = true; const old = btn.innerHTML; btn.innerHTML = `<span class="spinner"></span>Сохраняю…`;
  try {
    const r = S.editing ? await call("update_profile", S.editing, data) : await call("create_profile", data);
    if (!r.ok) { toast(r.error, "err"); return; }
    toast((S.editing ? "Профиль сохранён" : "Профиль создан") + (r.cookies ? ` · cookies: ${r.cookies}` + (r.live ? ` ${T("уже в открытом окне")}` : "") : ""));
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
const IP_KIND = { mobile: "мобильный", residential: "резидентный", datacenter: "серверный" };
async function loadProxies() {
  [S.proxies, S.sources] = await Promise.all([call("list_proxies"), call("list_proxy_sources")]);
  for (const id of [...S.selectedPx]) if (!S.proxies.some((x) => x.id === id)) S.selectedPx.delete(id);
  $("#cnt-proxies").textContent = S.proxies.length;
  $("#proxies-empty").hidden = S.proxies.length > 0;
  $("#proxies-body").closest("table").hidden = S.proxies.length === 0;
  const rate = (x) => (x.ok_count || x.fail_count) ? ` title="Успешных проверок: ${x.ok_count || 0}, неудачных: ${x.fail_count || 0}"` : "";
  const st = (x) => x.status === "ok" ? `<span class="status ok"${rate(x)}><span class="dot"></span>Работает${x.ms ? ` · ${x.ms} мс` : ""}</span>`
    : x.status === "error" ? `<span class="status error" title="${esc(x.error)}"><span class="dot"></span>Не отвечает</span>`
    : x.status === "checking" ? `<span class="status checking"><span class="dot"></span>Проверка…</span>`
    : `<span class="status idle"><span class="dot"></span>Не проверен</span>`;
  $("#proxies-body").innerHTML = S.proxies.map((x) => `
    <tr data-pid="${x.id}" class="${S.selectedPx.has(x.id) ? "selected" : ""}">
      <td><label class="check"><input type="checkbox" data-pcheck ${S.selectedPx.has(x.id) ? "checked" : ""}><span></span></label></td>
      <td><div class="proxy-line"><span class="scheme ${esc(x.scheme)}">${esc(x.scheme)}</span>${esc(x.host)}:${x.port}${x.auth ? icon("key").replace('class="ico"', 'class="ico key"') : ""}</div></td>
      <td>${st(x)}</td>
      <td>${x.ip ? `<div class="proxy-sub" style="color:var(--text)">${x.country ? `<span class="cc">${esc(x.country)}</span>` : ""}${esc(x.ip)}</div>
        <small class="faint">${esc(x.timezone || "")}${(x.ips || []).length > 1 ? ` · сменился ${x.ips.length - 1}×` : ""}</small>` : '<span class="faint">—</span>'}</td>
      <td>${x.kind ? `<span class="iptype ${x.kind}">${IP_KIND[x.kind]}</span>${x.flagged ? `<span class="iptype flagged" title="IP найден в базах прокси и VPN">в базах</span>` : ""}
        <div class="small muted ellipsis" title="${esc(x.isp || "")}">${esc(x.isp || "")}</div>` : '<span class="faint">—</span>'}</td>
      <td>${rentCell(x)}</td>
      <td class="muted">${x.profiles}${x.source ? `<div class="small faint" title="Из источника">${icon("download")}${esc((S.sources.find((s) => s.id === x.source) || {}).name || "источник")}</div>` : ""}</td>
      <td class="actions">
        <button class="btn btn-sm btn-ghost" data-pxcheck>${icon("activity")}Проверить</button>
        <button class="icon-btn" data-pxedit title="Изменить">${icon("edit")}</button>
        <button class="icon-btn" data-pxdel title="Удалить">${icon("trash")}</button>
      </td>
    </tr>`).join("");
  renderRentSummary();
  const all = $("#check-all-px");
  all.checked = S.proxies.length > 0 && S.selectedPx.size === S.proxies.length;
  all.indeterminate = S.selectedPx.size > 0 && S.selectedPx.size < S.proxies.length;
  renderBulk();
}

/* ---------------------------------------------------------------- 1.5: proxy rent */
const fmtMoney = (v, cur) => `${Number(v).toLocaleString("ru-RU", { maximumFractionDigits: 2 })} ${cur || "₽"}`;
function rentCell(x) {
  const price = x.price ? `<div>${esc(fmtMoney(x.price, x.currency))}</div>` : "";
  if (x.days_left === null || x.days_left === undefined) return price || '<span class="faint">—</span>';
  const d = x.days_left;
  const cls = d <= 1 ? "err-text" : d <= 3 ? "warn-text" : "faint";
  const [y, m, dd] = x.expires.split("-");
  const left = d < 0 ? "истёк" : d === 0 ? "сегодня" : `${d} ${plural(d, "день", "дня", "дней")}`;
  return `${price}<small class="${cls}">оплачен до ${dd}.${m}.${y.slice(2)} · ${left}</small>`;
}
function renderRentSummary() {
  const sums = {};
  for (const x of S.proxies) if (x.price) sums[x.currency || "₽"] = (sums[x.currency || "₽"] || 0) + x.price;
  const due = S.proxies.filter((x) => x.days_left !== null && x.days_left !== undefined && x.days_left <= 1).length;
  const parts = Object.entries(sums).map(([c, v]) => fmtMoney(v, c));
  $("#px-costs").innerHTML = (parts.length ? ` · ${T("Аренда:")} <b translate="no">${esc(parts.join(" + "))}</b>` : "")
    + (due ? ` · <span class="err-text">${T("продлить:")} ${due}</span>` : "");
  $("#cnt-proxies").classList.toggle("due", due > 0);
  $("#cnt-proxies").title = due ? T("Пора продлить прокси") : "";
}
function openRent(ids) {
  S.rentFor = ids;
  const one = ids.length === 1 ? S.proxies.find((x) => x.id === ids[0]) : null;
  $("#rent-title").textContent = ids.length === 1 ? "Аренда прокси" : `Аренда прокси: ${ids.length}`;
  $("#rent-price").value = one && one.price ? one.price : ""; $("#rent-expires").value = one ? one.expires || "" : "";
  $("#rent-currency").value = (one && one.currency) || "₽";
  $("#rent-overlay").hidden = false;
}
async function saveRent() {
  const data = { currency: $("#rent-currency").value };
  if ($("#rent-price").value.trim()) data.price = $("#rent-price").value;
  if ($("#rent-expires").value) data.expires = $("#rent-expires").value;
  const r = await call("set_proxy_rent", S.rentFor, data);
  if (!r.ok) { toast(r.error, "err"); return; }
  closeOverlays(); toast(`Сохранено: ${r.count}`); loadProxies();
}

function importTab(tab) {
  $$("#import-tabs .tab").forEach((t) => t.classList.toggle("active", t.dataset.itab === tab));
  $$("#import-overlay [data-ipane]").forEach((el) => { el.hidden = el.dataset.ipane !== tab; });
  if (tab === "accounts") {
    $("#acc-template-id").innerHTML = tplOptions("Без шаблона: по умолчанию");
    fillStatusSelect($("#acc-status"), "");
    $("#acc-folder").value = S.folder || "";
    previewAccounts();
  }
  if (tab === "table") {
    $("#tbl-template").innerHTML = tplOptions("Без шаблона: по умолчанию");
    fillStatusSelect($("#tbl-status"), "");
    $("#tbl-folder").value = S.folder || "";
  }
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
  resetTableImport();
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

/* ---------------------------------------------------------------- prompt */
function promptBox(title, text, value = "", okText = "OK", type = "text") {
  return new Promise((resolve) => {
    const o = $("#prompt-overlay"), inp = $("#prompt-input");
    inp.type = type;
    $("#prompt-title").textContent = title; $("#prompt-text").textContent = text; $("#prompt-ok").textContent = okText;
    inp.value = value; o.hidden = false; setTimeout(() => { inp.focus(); inp.select(); }, 30);
    const done = (v) => { o.hidden = true; $("#prompt-ok").onclick = null; o.onmousedown = null; inp.onkeydown = null; $("[data-pclose]", o).onclick = null; resolve(v); };
    const val = () => (type === "password" ? inp.value : inp.value.trim());
    $("#prompt-ok").onclick = () => done(val());
    $("[data-pclose]", o).onclick = () => done(null);
    o.onmousedown = (e) => { if (e.target === o) done(null); };
    inp.onkeydown = (e) => { if (e.key === "Enter") done(val()); if (e.key === "Escape") { e.stopPropagation(); done(null); } };
  });
}

/* ---------------------------------------------------------------- scripts */
let scriptsFor = [];
async function openScripts(ids) {
  closeMenu();
  scriptsFor = ids;
  const one = S.profiles.find((p) => p.id === ids[0]);
  $("#scripts-title").textContent = ids.length > 1 ? `Автоматизация · ${ids.length} ${plural(ids.length, "профиль", "профиля", "профилей")}` : `Автоматизация · ${one?.name || ""}`;
  $("#scripts-overlay").hidden = false;
  S.scenarios = await call("list_scenarios");
  $("#scn-run-list").innerHTML = S.scenarios.map((s) => `<div class="script-item" data-runscn="${s.id}">
      <div class="ext-icon">${icon("workflow")}</div><div class="ext-body"><b>${esc(s.name)}</b><p>${s.steps.length} ${plural(s.steps.length, "шаг", "шага", "шагов")}</p></div>
      <button class="btn btn-sm btn-start" data-run>${icon("play")}Запустить</button></div>`).join("") || `<p class="muted small">Сценариев нет: создайте на странице «Сценарии»</p>`;
  const list = await call("list_scripts");
  $("#script-list").innerHTML = list.length ? list.map((x) => `
    <div class="script-item" data-script="${esc(x.name)}">
      <div class="ext-icon">${icon("terminal")}</div>
      <div class="ext-body"><b>${esc(x.name)}</b><p>${esc(x.description) || "&nbsp;"}</p></div>
      <button class="btn btn-sm btn-start" data-run>${icon("play")}Запустить</button>
    </div>`).join("") : `<p class="muted">Скриптов нет. Положите .py файлы в папку скриптов.</p>`;
}
async function runScript(name) {
  const r = await call("run_script", scriptsFor, name);
  if (!r.ok) { toast(r.error, "err"); return; }
  toast(`Скрипт ${name}: ${scriptsFor.length} ${plural(scriptsFor.length, "профиль", "профиля", "профилей")}`, "info");
  closeOverlays();
  pollState();
}

/* ---------------------------------------------------------------- logs */
async function openLogs() {
  $("#logs-overlay").hidden = false;
  await refreshLogs();
}
async function refreshLogs() {
  const r = await call("read_log", 600);
  const v = $("#log-view");
  v.textContent = r.text || "Лог пуст";
  $("#log-path").textContent = r.path || "";
  v.parentElement.scrollTop = v.parentElement.scrollHeight;
}

/* ---------------------------------------------------------------- settings */
const API_DOC = (port, token) => `Базовый адрес: http://127.0.0.1:${port}/api/v1
Заголовок:     Authorization: Bearer ${token}

GET  /status                       версия, готовность браузера, запущенные
GET  /profiles[?folder=&tag=]      список профилей
POST /profiles                     создать: {"name", "proxy", "os", "folder", "tags", "start_url"}
GET  /profiles/<id>                профиль
POST /profiles/<id>/start          {"headless": false, "script": "x.py", "urls": [], "wait": true}
POST /profiles/<id>/stop
POST /profiles/<id>/open           {"urls": ["https://..."]}
GET  /profiles/<id>/tabs           открытые вкладки
GET  /profiles/<id>/cookies        cookies (JSON)
POST /profiles/<id>/cookies        импорт: JSON-массив или Netscape cookies.txt
POST /profiles/<id>/script         {"name": "x.py", "wait": true}
GET  /scripts                      список скриптов

Пример (Python):
import requests
api = "http://127.0.0.1:${port}/api/v1"
h = {"Authorization": "Bearer ${token}"}
pid = requests.get(f"{api}/profiles", headers=h).json()["profiles"][0]["id"]
requests.post(f"{api}/profiles/{pid}/start", json={"urls": ["https://example.com"]}, headers=h)`;

function fmtSize(b) { return b > 1048576 ? `${(b / 1048576).toFixed(1)} МБ` : `${Math.max(1, Math.round(b / 1024))} КБ`; }

async function loadSettings() {
  const st = S.settings = await call("get_settings");
  S.fields = st.custom_fields || []; S.templates = st.templates || [];
  renderCfEdit(S.fields); renderTplList(); loadTeam();
  chromiumInfo(true).then((i) => { const b = i.browsers || []; $("#chromium-found").textContent = b.length ? `Найден: ${b.map((x) => `${x.name} ${x.version.split(".")[0]}`).join(", ")}` : "Chrome или Edge не найден"; });
  $("#search-engine").innerHTML = (st.search_engines || []).map((n) => `<option value="${esc(n)}">${esc(n)}</option>`).join("");
  $$("[data-set]").forEach((el) => {
    const v = st[el.dataset.set];
    if (el.type === "checkbox") el.checked = !!v;
    else if (el.dataset.list !== undefined) el.value = (v || []).join("\n");
    else el.value = v ?? "";
  });
  $("#api-token").value = st.api_token;
  $("#api-state").innerHTML = st.api_enabled
    ? (st.api_running ? `<span class="ok-text">Работает: http://127.0.0.1:${st.api_port}/api/v1</span>` : `<span class="err-text">Не запущен: ${esc(st.api_error || "ошибка")}</span>`)
    : "Выключен";
  $("#api-doc").textContent = API_DOC(st.api_port, st.api_token);
  $("#enc-state").textContent = st.master_encrypt
    ? "Логины, пароли, ключи 2FA, прокси и токены зашифрованы мастер-паролем (AES-256). Без пароля приложения их не прочитать."
    : st.encryption
    ? "Прокси (с логинами и паролями) хранятся на диске зашифрованными средствами Windows (DPAPI): расшифровать их может только ваша учётная запись Windows на этом ПК. Пароль на приложение закрывает доступ к интерфейсу."
    : "Шифрование прокси доступно только в Windows. Пароль на приложение закрывает доступ к интерфейсу.";
  $("#pw-old-row").hidden = !st.password_set;
  $("#pw-remove").hidden = !st.password_set;
  $("#pw-new-label").textContent = st.password_set ? "Новый пароль" : "Пароль на вход в приложение";
  $("#pw-old").value = ""; $("#pw-new").value = "";
  $("#btn-lock").hidden = !st.password_set;
  renderBackups(st.backups, st.last_backup);
  S.statuses = st.statuses || [];
  renderStatusEdit(S.statuses);
  renderTrash(st.trash);
  renderTelegram(st.telegram);
  renderCloud(st.cloud);
  $("#mk-row").hidden = !st.master_supported;
  $("#mk-toggle").checked = !!st.master_encrypt;
  $("#mk-toggle").disabled = !st.password_set;
  $("#mk-row").title = st.password_set ? "" : "Сначала задайте пароль на приложение";
  applyTheme(st.theme);
  loadTasks();
  renderUpdate(st.update);
}

let saveTimer = null;
function settingChanged(el) {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(async () => {
    const data = {};
    $$("[data-set]").forEach((x) => {
      data[x.dataset.set] = x.type === "checkbox" ? x.checked : x.dataset.list !== undefined ? x.value.split("\n") : x.type === "number" ? Number(x.value) : x.value;
    });
    const r = await call("set_settings", data);
    if (!r.ok) toast(r.error, "err"); else toast("Настройки сохранены");
    if (r.ok && el.dataset.set === "language" && window.I18N && I18N.set(el.value)) { location.reload(); return; }
    loadSettings();
  }, el.tagName === "TEXTAREA" || el.type === "number" ? 700 : 0);
}

function renderBackups(list, last) {
  $("#backup-list").innerHTML = (list || []).map((b) => `
    <div class="backup-item" data-backup="${esc(b.name)}">
      ${icon("archive")}<div class="grow"><b>${esc(new Date(b.created).toLocaleString("ru-RU"))}</b>
      <small class="muted">${b.broken ? "повреждён" : `${b.profiles} ${plural(b.profiles, "профиль", "профиля", "профилей")} · ${fmtSize(b.size)}`}</small></div>
      <button class="btn btn-sm btn-ghost" data-restore ${b.broken ? "disabled" : ""}>${icon("refresh")}Восстановить</button>
      <button class="icon-btn" data-bdel title="Удалить">${icon("trash")}</button>
    </div>`).join("") || `<p class="muted small">Бэкапов пока нет${last ? "" : ": первый создастся автоматически"}</p>`;
}

function renderUpdate(u) {
  if (!u) return;
  const show = u.state === "available" && !S.updateHidden;
  $("#update-dot").hidden = u.state !== "available";
  $("#update-banner").hidden = !show && u.state !== "downloading";
  $("#update-text").textContent = u.state === "downloading" ? `${u.message} ${u.progress}%` : u.message;
  $("#update-install").hidden = !u.can_install || u.state === "downloading";
  $("#update-notes").hidden = u.state === "downloading";
  if (!$("#page-settings").hidden) {
    $("#update-state").textContent = `Установлена версия ${u.current}. ${u.state === "idle" ? "" : u.message}${u.state === "downloading" ? ` ${u.progress}%` : ""}`;
    $("#update-install-2").hidden = !(u.state === "available");
    $("#update-install-2").innerHTML = u.can_install ? `${icon("download")}Установить` : `${icon("download")}Открыть страницу релиза`;
  }
  S.update = u;
}
async function installUpdate() {
  const u = S.update;
  if (!u?.can_install) { if (u?.latest?.url) call("open_url", u.latest.url); return; }
  if (S.profiles.some((p) => p.running) && !(await confirmBox("Установить обновление?", "Запущенные профили будут закрыты, приложение перезапустится.", "Обновить"))) return;
  closeOverlays();
  const r = await call("install_update");
  if (!r.ok) toast(r.error, "err"); else toast("Скачиваю обновление…", "info");
}
function openNotes() {
  const u = S.update; if (!u?.latest) return;
  $("#notes-title").textContent = `Версия ${u.latest.version}`;
  $("#notes-text").textContent = u.latest.notes || "Описание изменений не указано.";
  $("#notes-install").innerHTML = u.can_install ? `${icon("download")}Обновить` : `${icon("download")}Скачать`;
  $("#notes-overlay").hidden = false;
}

/* ---------------------------------------------------------------- lock */
function showLock(on) {
  S.locked = on;
  $("#lock").hidden = !on;
  if (on) { closeOverlays(); $("#lock-input").value = ""; $("#lock-err").textContent = ""; setTimeout(() => $("#lock-input").focus(), 50); }
}

/* ---------------------------------------------------------------- native file pickers */
async function pickProfiles() {
  const r = await call("pick_import_profiles");
  if (r.cancelled) return;
  if (r.names?.length) { toast(r.names.length > 1 ? `Импортировано профилей: ${r.names.length}` : `Профиль «${r.names[0]}» импортирован`); closeOverlays(); showPage("profiles"); await loadProfiles(); }
  if (r.errors?.length) toast(r.errors.join("; "), "err");
}
async function pickExtensions() {
  const r = await call("pick_extensions");
  if (r.cancelled) return;
  if (r.names?.length) toast(`Добавлено расширений: ${r.names.length}`);
  if (r.errors?.length) toast(r.errors.join("; "), "err");
  loadExtensions();
}

/* ---------------------------------------------------------------- windows */
function openWindowsMenu(btn) {
  const m = $("#row-menu");
  menuFor = "__windows";
  m.innerHTML = `<button data-w="grid">${icon("grid")}Сеткой</button><button data-w="cascade">${icon("cascade")}Каскадом</button>
    <hr><button data-wgroups>${icon("layers")}Группы окон…</button>`;
  m.hidden = false;
  const r = btn.getBoundingClientRect();
  m.style.left = `${r.left}px`; m.style.top = `${r.bottom + 6}px`;
}
async function arrangeWindows(mode) {
  closeMenu();
  const r = await call("arrange_windows", mode);
  if (!r.ok) toast(r.error, "info"); else toast(`Окон разложено: ${r.count}`);
}

/* ---------------------------------------------------------------- bulk create */
const bulkForm = { os: "", proxy: "none", ptype: "http" };
function openBulk() {
  $("#bulk-template").innerHTML = tplOptions("Без шаблона: параметры по умолчанию");
  $("#bulk-start").value = S.profiles.length + 1;
  $("#bulk-folder").value = S.folder || "";
  $("#bulk-proxies").value = "";
  Object.assign(bulkForm, { os: "windows", proxy: "none", ptype: "http" });
  renderBulkForm();
  $("#bulk-overlay").hidden = false;
  setTimeout(() => $("#bulk-n").select(), 50);
}
function renderBulkForm() {
  setSeg($("#bulk-os"), "v", bulkForm.os);
  setSeg($("#bulk-proxy"), "v", bulkForm.proxy);
  setSeg($("#bulk-ptype"), "v", bulkForm.ptype);
  $("#bulk-proxy-list").hidden = bulkForm.proxy !== "list";
  $("[data-v='']", $("#bulk-os")).disabled = !$("#bulk-template").value;
  if (!$("#bulk-template").value && bulkForm.os === "") { bulkForm.os = "windows"; setSeg($("#bulk-os"), "v", "windows"); }
}
async function doBulk() {
  const data = {
    count: Number($("#bulk-n").value), prefix: $("#bulk-prefix").value, start: Number($("#bulk-start").value),
    template_id: $("#bulk-template").value, os: bulkForm.os, folder: $("#bulk-folder").value.trim(), tags: $("#bulk-tags").value,
    proxies_mode: bulkForm.proxy, proxies_text: $("#bulk-proxies").value, proxy_type: bulkForm.ptype,
  };
  const r = await call("bulk_create", data);
  if (!r.ok) { toast(r.error, "err"); return; }
  closeOverlays();
  toast(`Создаю ${data.count} ${plural(data.count, "профиль", "профиля", "профилей")}…`, "info");
  pollState();
}

/* ---------------------------------------------------------------- synchronizer */
function renderSync(st) {
  S.sync = st;
  $("#sync-banner").hidden = !st.active;
  $("#btn-sync").classList.toggle("on", !!st.active);
  if (st.active) {
    $("#sync-text").innerHTML = `Синхронизация: <b>${esc(st.leader_name)}</b> → ${st.follower_names.map(esc).join(", ")}`;
    S.lastSyncEnd = "";
  }
  if (st.ended && st.ended !== S.lastSyncEnd) { S.lastSyncEnd = st.ended; toast(st.ended, "info"); }
}
function openSync() {
  if (S.sync?.active) { toast("Синхронизация уже идёт: остановите её на полоске сверху", "info"); return; }
  const running = S.profiles.filter((p) => p.state === "running");
  if (running.length < 2) { toast("Запустите хотя бы два профиля: ведущий и ведомый", "info"); return; }
  const sel = [...S.selected].filter((id) => running.some((p) => p.id === id));
  $("#sync-leader").innerHTML = running.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
  $("#sync-leader").value = sel[0] || running[0].id;
  renderSyncFollowers();
  call("get_settings").then((st) => { $("#sync-delay").value = st.sync_delay_max || 0; });
  $("#sync-overlay").hidden = false;
}
function renderSyncFollowers() {
  const lead = $("#sync-leader").value;
  const running = S.profiles.filter((p) => p.state === "running" && p.id !== lead);
  $("#sync-followers").innerHTML = running.map((p) =>
    `<label class="check-row"><input type="checkbox" value="${p.id}" checked> ${esc(p.name)}${p.folder ? ` <span class="faint">· ${esc(p.folder)}</span>` : ""}</label>`).join("");
}
async function startSync() {
  const followers = $$("#sync-followers input:checked").map((x) => x.value);
  await call("set_settings", { sync_delay_max: Number($("#sync-delay").value) || 0 });
  const r = await call("sync_start", $("#sync-leader").value, followers, $("#sync-arrange").checked);
  if (!r.ok) { toast(r.error, "err"); return; }
  closeOverlays();
  toast(`Синхронизация запущена: ${r.count} ${plural(r.count, "ведомый", "ведомых", "ведомых")}. Действуйте в окне ведущего`);
  pollState();
}

/* ---------------------------------------------------------------- statuses, account, journal */
const statusColor = (name) => (S.statuses.find((s) => s.name === name) || {}).color || "#8a90a6";
function statusBadge(p) {
  if (!p.status) return "";
  const c = statusColor(p.status);
  return `<button class="pstatus" data-pstatus style="color:${c};background:${c}22;border-color:${c}55" title="Сменить статус">${esc(p.status)}</button>`;
}
function openStatusMenu(btn, ids) {
  const m = $("#row-menu");
  menuFor = "__status";
  S.statusFor = ids;
  m.innerHTML = S.statuses.map((s) => `<button data-st="${esc(s.name)}"><span class="sdot" style="background:${s.color}"></span>${esc(s.name)}</button>`).join("")
    + `<hr><button data-st="">${icon("x")}Без статуса</button>`;
  m.hidden = false;
  const r = btn.getBoundingClientRect();
  m.style.left = `${Math.min(r.left, innerWidth - m.offsetWidth - 8)}px`;
  m.style.top = `${r.bottom + 6 + m.offsetHeight <= innerHeight - 8 ? r.bottom + 6 : Math.max(8, r.top - m.offsetHeight - 6)}px`;
}
async function setStatus(name) {
  const ids = S.statusFor || [];
  closeMenu();
  const r = await call("set_status", ids, name);
  if (!r.ok) toast(r.error, "err"); else toast(name ? `Статус «${name}»` : "Статус снят");
  loadProfiles();
}
function fillStatusSelect(sel, value, allowEmpty = true) {
  sel.innerHTML = (allowEmpty ? `<option value="">Без статуса</option>` : "") + S.statuses.map((s) => `<option value="${esc(s.name)}">${esc(s.name)}</option>`).join("");
  sel.value = value || "";
}
let totpTimer = null;
async function updateTotp() {
  const f = $("#profile-form");
  const secret = f.totp.value.trim();
  $("#totp-box").hidden = !secret;
  $("#totp-err").hidden = true;
  if (!secret) return;
  const r = await call("preview_totp", secret);
  if (!r.ok) { $("#totp-box").hidden = true; $("#totp-err").hidden = false; $("#totp-err").textContent = r.error; return; }
  $("#totp-code").textContent = r.code.length === 6 ? `${r.code.slice(0, 3)} ${r.code.slice(3)}` : r.code;
  $("#totp-code").dataset.code = r.code;
  $("#totp-bar").style.width = `${(r.left / 30) * 100}%`;
  $("#totp-bar").classList.toggle("low", r.left <= 5);
}
function startTotp() { clearInterval(totpTimer); updateTotp(); totpTimer = setInterval(() => { if ($("#drawer-overlay").hidden) clearInterval(totpTimer); else updateTotp(); }, 1000); }
const JOURNAL_ICON = { launch: "play", stop: "stop", ip: "globe", error: "alert", proxy: "shuffle", edit: "edit", status: "tag",
  cookies: "cookie", trash: "trash", restore: "refresh", script: "terminal", warmup: "flame", check: "scan", sync: "sync" };
async function loadExtra(id) {
  $("#ip-extra").hidden = true;
  if (!id) return;
  const r = await call("profile_extra", id);
  if (!r.ok || S.editing !== id) return;
  $("#ip-extra").hidden = false;
  $("#traffic-line").innerHTML = `Всего: <b>${esc(r.traffic)}</b> · последний запуск: ${esc(r.traffic_last)}${r.traffic_now ? ` · сейчас: <b>${esc(r.traffic_now)}</b>` : ""}`;
  $("#ip-hist").innerHTML = (r.ip_history || []).map((h, i) => `<div class="${i ? "" : "cur"}">${h.cc ? `<span class="cc">${esc(h.cc)}</span>` : ""}<code>${esc(h.ip)}</code>
    <small class="faint">${esc(new Date(h.at).toLocaleString("ru-RU", { dateStyle: "short", timeStyle: "short" }))}</small></div>`).join("")
    || `<p class="muted small">Появится после первого запуска или проверки прокси</p>`;
}

/* ---------------------------------------------------------------- fingerprint report */
let fprTimer = null;
async function openFpReport(id, again = false) {
  const p = S.profiles.find((x) => x.id === id);
  S.fprFor = id;
  $("#fpr-title").textContent = `Проверка отпечатка · ${p ? p.name : ""}`;
  const cur = again ? {} : await call("fp_report", id);
  $("#fpr-overlay").hidden = false;
  if (!cur.rows || again) {
    const r = await call("fp_check", id);
    if (!r.ok) { renderFpReport({ error: r.error }); return; }
  }
  pollFpReport();
}
async function pollFpReport() {
  clearTimeout(fprTimer);
  if ($("#fpr-overlay").hidden || !S.fprFor) return;
  const r = await call("fp_report", S.fprFor);
  renderFpReport(r);
  if (r.busy) fprTimer = setTimeout(pollFpReport, 1000);
}
function renderFpReport(r) {
  $("#fpr-wait").hidden = !r.busy;
  $("#fpr-msg").textContent = r.message || "Проверяю…";
  $("#fpr-err").hidden = !r.error; $("#fpr-err").textContent = r.error ? `Не получилось: ${r.error}` : "";
  $("#fpr-body").hidden = !r.rows || r.busy;
  $("#fpr-again").disabled = !!r.busy;
  if (!r.rows) return;
  const lvl = r.score >= 85 ? "ok" : r.score >= 60 ? "warn" : "fail";
  $("#fpr-score").className = `fpr-score ${lvl}`; $("#fpr-score").textContent = r.score;
  const fails = r.rows.filter((x) => x.level === "fail").length, warns = r.rows.filter((x) => x.level === "warn").length;
  $("#fpr-verdict").textContent = fails ? `Есть проблемы: ${fails}` : warns ? "В целом хорошо, есть замечания" : "Всё чисто";
  $("#fpr-sub").textContent = `Проверено ${r.at}. Значения взяты изнутри профиля, так же их видят сайты.`;
  const mark = { ok: "check", warn: "alert", fail: "x" };
  $("#fpr-rows").innerHTML = r.rows.map((x) => `<tr class="fpr-${x.level}"><td class="fpr-ico">${icon(mark[x.level])}</td>
    <td class="fpr-name">${esc(x.name)}</td><td><div class="fpr-val">${esc(x.value)}</div>${x.note ? `<small class="fpr-note">${esc(x.note)}</small>` : ""}
    ${x.how ? `<small class="fpr-how">${icon("info")}${esc(x.how)}</small>` : ""}</td>
    <td class="fpr-act">${x.fix ? `<button class="btn btn-sm btn-ghost" data-fpfix="${esc(x.fix)}">Исправить</button>` : ""}</td></tr>`).join("");
  const fixes = [...new Set(r.rows.map((x) => x.fix).filter(Boolean))];
  $("#fpr-fixall").hidden = fixes.length < 2;
  $("#fpr-fixall").onclick = () => fpFix(fixes);
}
async function fpFix(fixes) {
  if (!S.fprFor) return;
  renderFpReport({ busy: true, message: "исправляю и перезапускаю профиль…" });
  const r = await call("fp_fix", S.fprFor, fixes);
  if (!r.ok) { toast(r.error, "err"); pollFpReport(); return; }
  toast(`Исправлено: ${r.done.join(", ")}`);
  openFpReport(S.fprFor, true);   // check again with the new settings
}

/* ---------------------------------------------------------------- proxy sources */
function openSources() { editSource(null); renderSources(); $("#src-overlay").hidden = false; }
function renderSources() {
  $("#src-list").innerHTML = (S.sources || []).map((s) => `
    <div class="backup-item" data-src="${s.id}">
      ${icon("download")}<div class="grow"><b>${esc(s.name)}</b>
      <small class="muted">${s.count} прокси · ${s.every ? `обновление раз в ${s.every >= 60 ? `${s.every / 60} ч` : `${s.every} мин`}` : "вручную"}${s.fetched ? ` · загружен ${esc(new Date(s.fetched).toLocaleString("ru-RU", { dateStyle: "short", timeStyle: "short" }))}` : ""}</small>
      ${s.error ? `<small class="err-text">${esc(s.error)}</small>` : ""}</div>
      <button class="btn btn-sm btn-ghost" data-srcfetch>${icon("refresh")}Обновить</button>
      <button class="icon-btn" data-srcedit title="Изменить">${icon("edit")}</button>
      <button class="icon-btn" data-srcdel title="Удалить">${icon("trash")}</button>
    </div>`).join("") || `<p class="muted small">Источников пока нет</p>`;
}
function editSource(s) {
  S.srcEdit = s ? s.id : "";
  $("#src-form-title").textContent = s ? `Изменить: ${s.name}` : "Добавить источник";
  $("#src-name").value = s ? s.name : ""; $("#src-url").value = s ? s.url : "";
  $("#src-type").value = s ? s.type : "http"; $("#src-every").value = String(s ? s.every : 60);
  $("#src-cancel").hidden = !s;
}
async function saveSource() {
  const btn = $("#src-save"); btn.disabled = true;
  try {
    const r = await call("save_proxy_source", { id: S.srcEdit, name: $("#src-name").value, url: $("#src-url").value.trim(),
      type: $("#src-type").value, every: +$("#src-every").value });
    if (r.ok) { toast(`Загружено прокси: ${r.count}${r.bad ? `, не разобрано строк: ${r.bad}` : ""}`); editSource(null); }
    else toast(r.error, "err");
    await loadProxies(); renderSources();
  } finally { btn.disabled = false; }
}

/* ---------------------------------------------------------------- edit a saved proxy */
/** "ip:port:login:pass", "login:pass@ip:port", "login:pass:ip:port", "scheme://..." -> parts (null if not a proxy). */
function splitProxy(text) {
  let s = (text || "").trim(), scheme = "";
  const m = s.match(/^(https?|socks5h?|socks4):\/\//i);
  if (m) { scheme = m[1].toLowerCase().replace("socks5h", "socks5").replace("https", "http"); s = s.slice(m[0].length); }
  s = s.replace(/\/+$/, "");
  const port = (v) => /^\d{1,5}$/.test(v) && +v > 0 && +v < 65536;
  let host = "", p = "", user = "", pass = "";
  if (s.includes("@")) {
    const at = s.lastIndexOf("@"), auth = s.slice(0, at), hp = s.slice(at + 1);
    const i = auth.indexOf(":"); user = i < 0 ? auth : auth.slice(0, i); pass = i < 0 ? "" : auth.slice(i + 1);
    const j = hp.lastIndexOf(":"); host = hp.slice(0, j); p = hp.slice(j + 1);
    try { user = decodeURIComponent(user); pass = decodeURIComponent(pass); } catch (_) { /* keep as is */ }
  } else {
    const parts = s.split(":");
    if (parts.length === 2) [host, p] = parts;
    else if (parts.length >= 4 && port(parts[1])) { host = parts[0]; p = parts[1]; user = parts[2]; pass = parts.slice(3).join(":"); }
    else if (parts.length >= 4 && port(parts[3])) { user = parts[0]; pass = parts[1]; host = parts[2]; p = parts[3]; }
    else return null;
  }
  if (!host || !port(p)) return null;
  return { scheme, host, port: p, user, pass };
}
function pxeFill(parts) {
  if (parts.scheme) pxeScheme(parts.scheme);
  $("#pxe-host").value = parts.host; $("#pxe-port").value = parts.port; $("#pxe-user").value = parts.user; $("#pxe-pass").value = parts.pass;
}
function pxeScheme(v) { S.pxeScheme = v; setSeg($("#pxe-scheme"), "scheme", v); }
function pxeUrl() {
  const host = $("#pxe-host").value.trim(), port = $("#pxe-port").value.trim();
  const user = $("#pxe-user").value, pass = $("#pxe-pass").value;
  const auth = user ? `${encodeURIComponent(user)}:${encodeURIComponent(pass)}@` : "";
  return `${S.pxeScheme}://${auth}${host}:${port}`;
}
function openProxyEdit(id) {
  const x = S.proxies.find((p) => p.id === id); if (!x) return;
  S.pxeFor = id;
  const parts = splitProxy(x.url) || { scheme: x.scheme, host: x.host, port: String(x.port), user: "", pass: "" };
  pxeScheme(parts.scheme || x.scheme || "http"); pxeFill(parts);
  $("#pxe-paste").value = ""; $("#pxe-pass").type = "password"; $("#pxe-err").hidden = true; $("#pxe-test-res").textContent = "";
  $("#pxe-note").textContent = x.profiles
    ? `Профили с этим прокси (${x.profiles}) тоже получат новый. У запущенных он заработает со следующего запуска.`
    : "Этот прокси пока не назначен ни одному профилю.";
  $("#pxe-price").value = x.price || ""; $("#pxe-currency").value = x.currency || "₽"; $("#pxe-expires").value = x.expires || "";
  $("#pxe-overlay").hidden = false;
  setTimeout(() => $("#pxe-paste").focus(), 50);
}
function pxeValidate() {
  const err = !$("#pxe-host").value.trim() ? "Укажите IP или хост"
    : !/^\d{1,5}$/.test($("#pxe-port").value.trim()) || +$("#pxe-port").value > 65535 ? "Порт: число от 1 до 65535" : "";
  $("#pxe-err").hidden = !err; $("#pxe-err").textContent = err;
  return !err;
}
function bindProxyEdit() {
  $("#pxe-scheme").addEventListener("click", (e) => { const b = e.target.closest("[data-scheme]"); if (b) pxeScheme(b.dataset.scheme); });
  $("#pxe-paste").addEventListener("input", (e) => {
    const parts = splitProxy(e.target.value);
    e.target.classList.toggle("bad", !!e.target.value.trim() && !parts);
    if (parts) pxeFill(parts);
  });
  // a whole proxy line pasted into the host field is split as well
  $("#pxe-host").addEventListener("input", (e) => {
    if (!e.target.value.includes(":") && !e.target.value.includes("@")) return;
    const parts = splitProxy(e.target.value); if (parts) pxeFill(parts);
  });
  $("#pxe-eye").onclick = () => { const i = $("#pxe-pass"); i.type = i.type === "password" ? "text" : "password"; };
  $("#pxe-test").onclick = async () => {
    if (!pxeValidate()) return;
    const out = $("#pxe-test-res"); out.textContent = "проверяю…"; out.className = "muted small";
    const r = await call("test_proxy", pxeUrl(), S.pxeScheme);
    out.textContent = r.ok ? `работает · ${r.ip} ${r.country || ""}` : r.error; out.className = `small ${r.ok ? "ok-text" : "err-text"}`;
  };
  $("#pxe-save").onclick = async () => {
    if (!pxeValidate()) return;
    const r = await call("update_proxy", S.pxeFor, pxeUrl(), S.pxeScheme);
    if (!r.ok) { $("#pxe-err").hidden = false; $("#pxe-err").textContent = r.error; return; }
    const rent = await call("set_proxy_rent", [S.pxeFor], { price: $("#pxe-price").value, currency: $("#pxe-currency").value, expires: $("#pxe-expires").value });
    if (!rent.ok) { $("#pxe-err").hidden = false; $("#pxe-err").textContent = rent.error; return; }
    closeOverlays();
    toast(r.profiles ? `Прокси изменён, профилей обновлено: ${r.profiles}` : "Прокси изменён");
    await loadProxies(); loadProfiles();
  };
}

/* ---------------------------------------------------------------- sync between PCs */
function renderCloud(c) {
  if (!c) return;
  $("#cl-kind").value = c.kind; $("#cl-path").value = c.path; $("#cl-user").value = c.user;
  $("#cl-pass").value = ""; $("#cl-pass").placeholder = c.pass_set ? "сохранён" : "";
  $("#cl-secret").value = ""; $("#cl-secret").placeholder = c.secret_set ? "сохранён" : "придумайте фразу";
  $("#cl-every").value = String(c.every || 0); $("#cl-device").value = c.device; $("#cl-onclose").checked = c.on_close;
  cloudKind(); renderCloudState(c);
}
function cloudKind() {
  const k = $("#cl-kind").value;
  $("#cl-fields").hidden = !k; $("#cl-auth").hidden = k !== "webdav"; $("#cl-now").hidden = !S.settings?.cloud?.kind;
  $("#cl-path-label").textContent = k === "webdav" ? "Адрес WebDAV" : "Папка";
  $("#cl-path").placeholder = k === "webdav" ? "https://webdav.yandex.ru/  или  https://cloud.example.com/remote.php/dav/files/me/" : "D:\\Dropbox\\anty";
}
function renderCloudState(c) {
  const last = S.settings?.cloud?.last;
  $("#cl-state").innerHTML = c.busy ? `<span class="spinner inline"></span> ${esc(c.message || "Синхронизация…")}`
    : c.error ? `<span class="err-text">${esc(c.error)}</span>`
    : c.message ? `<span class="ok-text">${esc(c.message)}</span>`
    : last ? `Последняя синхронизация: ${esc(new Date(last).toLocaleString("ru-RU"))}` : "";
  $("#cl-now").disabled = !!c.busy;
}

/* ---------------------------------------------------------------- telegram */
function renderTelegram(t) {
  if (!t) return;
  $("#tg-token").value = ""; $("#tg-token").placeholder = t.token_set ? `сохранён: ${t.token_hint}` : "123456789:AA…";
  $("#tg-enabled").checked = t.enabled;
  $$("[data-tgn]").forEach((c) => { c.checked = (t.notify || []).includes(c.dataset.tgn); });
  const bot = t.username ? `<b>@${esc(t.username)}</b>` : "боту";
  let html;
  if (!t.enabled) html = `<span class="muted">Бот выключен</span>`;
  else if (t.error) html = `<span class="err-text">${esc(t.error)}</span>`;
  else if (t.bound) html = `<span class="ok-text">Работает, чат привязан</span>. Команды: /list /run /stop /stopall /shot /ip /scn /help`;
  else html = `Отправьте ${bot} в Telegram сообщение <code class="tg-code">/start ${esc(t.code)}</code>, чтобы привязать свой чат`;
  $("#tg-state").innerHTML = html;
  $("#tg-unbind").hidden = !t.bound;
  $("#tg-test").hidden = !t.bound;
  clearTimeout(S.tgTimer);
  if (t.enabled && !t.bound && S.page === "settings") S.tgTimer = setTimeout(async () => renderTelegram((await call("get_settings")).telegram), 3000);
}

async function loadJournal(id) {
  const list = await call("journal", id);
  $("#journal").innerHTML = list.map((e) => `<div class="jitem ${e.kind}">${icon(JOURNAL_ICON[e.kind] || "info")}
    <div class="grow"><div>${esc(e.text)}</div><small class="faint">${esc(new Date(e.t).toLocaleString("ru-RU"))}${e.by ? ` · <span translate="no">${esc(e.by)}</span>` : ""}</small></div></div>`).join("")
    || `<p class="muted small">Записей пока нет: здесь появятся запуски, IP, изменения и ошибки</p>`;
}
async function copyTotp(id) {
  const r = await call("totp_code", id);
  if (!r.ok) { toast(r.error, "err"); return; }
  if (await copyText(r.code)) toast(`Код 2FA ${r.code} скопирован (ещё ${r.left} с)`);
}

/* ---------------------------------------------------------------- bulk edit */
let beColor = "";
function openBulkEdit(ids) {
  S.beditFor = ids;
  $("#bedit-title").textContent = `Массовое редактирование: ${ids.length} ${plural(ids.length, "профиль", "профиля", "профилей")}`;
  $$("[data-be]").forEach((x) => { x.checked = false; });
  fillStatusSelect($("#be-status"), "");
  ["#be-folder", "#be-tags", "#be-proxies", "#be-start_url", "#be-notes", "#be-cf-val"].forEach((s) => { $(s).value = ""; });
  $("#be-cf-row").hidden = !S.fields.length;
  rotPoolOptions($("#be-rot-pool"), ""); $("#be-rot-mode").value = ""; $("#be-rot-country").value = "";
  $("#be-cf").innerHTML = S.fields.map((x) => `<option value="${x.id}" translate="no">${esc(x.name)}</option>`).join("");
  beColor = "";
  renderBeColors();
  renderBedit();
  $("#bedit-overlay").hidden = false;
}
function renderBeColors() {
  $("#be-colors").innerHTML = S.colors.map((x) => `<button type="button" data-becolor="${x}" class="${x === beColor ? "active" : ""}" style="${x ? `background:${x};outline-color:${x}` : ""}">${x ? "" : icon("x")}</button>`).join("");
}
function renderBedit() {
  $$(".bedit-row").forEach((row) => row.classList.toggle("on", $("[data-be]", row).checked));
  $("#be-proxies").hidden = $("#be-proxy-mode").value !== "list";
  $("#be-ptype").hidden = $("#be-proxy-mode").value !== "list";
  $("#be-rot-hours").hidden = $("#be-rot-mode").value !== "hours";
}
async function doBulkEdit() {
  const on = (k) => $(`[data-be="${k}"]`).checked;
  const data = {}, fp = {};
  if (on("folder")) data.folder = $("#be-folder").value.trim();
  if (on("status")) data.status = $("#be-status").value;
  if (on("tags")) { data.tags = $("#be-tags").value; data.tags_mode = $("#be-tags-mode").value; }
  if (on("proxy")) {
    const mode = $("#be-proxy-mode").value;
    if (mode === "none") data.proxy = "";
    else if (mode === "saved") {
      const px = (await call("list_proxies")).filter((x) => x.status !== "error").map((x) => x.url);
      if (!px.length) { toast("В списке прокси нет рабочих прокси", "err"); return; }
      data.proxies = px;
    } else {
      if (!$("#be-proxies").value.trim()) { toast("Вставьте прокси, по одному на строку", "err"); return; }
      data.proxies = $("#be-proxies").value; data.proxy_type = $("#be-ptype").value;
    }
  }
  if (on("rotation")) Object.assign(data, { rotation: $("#be-rot-mode").value, rotation_hours: Number($("#be-rot-hours").value) || 24,
    rotation_pool: $("#be-rot-pool").value, rotation_country: $("#be-rot-country").value.trim() });
  if (on("color")) data.color = beColor;
  if (on("os")) data.os = $("#be-os").value;
  if (on("start_url")) data.start_url = $("#be-start_url").value.trim();
  if (on("notes")) data.notes = $("#be-notes").value;
  if (on("cf") && $("#be-cf").value) data.fields = { [$("#be-cf").value]: $("#be-cf-val").value.trim() };
  for (const k of ["webrtc", "canvas", "geolocation"]) if (on(k)) fp[k] = $(`#be-${k}`).value;
  for (const k of ["economy", "block_images", "restore_tabs"]) if (on(k)) data[k] = $(`#be-${k}`).checked;
  if (Object.keys(fp).length) data.fp = fp;
  if (!Object.keys(data).length) { toast("Отметьте, что поменять", "info"); return; }
  const btn = $("#bedit-go"); btn.disabled = true;
  try {
    const r = await call("bulk_update", S.beditFor, data);
    if (!r.ok) { toast(r.error, "err"); return; }
    toast(r.message, r.skipped ? "info" : "ok");
    closeOverlays();
    loadProfiles();
  } finally { btn.disabled = false; }
}

/* ---------------------------------------------------------------- settings: statuses, trash, theme */
function renderStatusEdit(list) {
  S.statusDraft = list.map((s) => ({ ...s, old: s.old ?? s.name }));
  $("#status-edit").innerHTML = S.statusDraft.map((s, i) => `<div class="status-row" data-si="${i}">
    <input value="${esc(s.name)}" data-sname maxlength="30">
    <div class="colors small">${S.colors.slice(1).map((c) => `<button type="button" data-scolor="${c}" class="${c === s.color ? "active" : ""}" style="background:${c};outline-color:${c}"></button>`).join("")}</div>
    <button class="icon-btn" data-sdel title="Удалить">${icon("trash")}</button></div>`).join("");
}
function renderTrash(list) {
  $("#trash-list").innerHTML = (list || []).map((t) => `<div class="backup-item" data-trash="${esc(t.key)}">
      ${icon(OS_ICON[t.os] || "globe")}<div class="grow"><b>${esc(t.name)}</b><small class="muted">${t.folder ? `${esc(t.folder)} · ` : ""}удалён ${esc(ago(t.deleted))}</small></div>
      <button class="btn btn-sm btn-ghost" data-trestore>${icon("refresh")}Восстановить</button>
      <button class="icon-btn" data-tpurge title="Удалить навсегда">${icon("x")}</button></div>`).join("")
    || `<p class="muted small">Корзина пуста</p>`;
}
function applyTheme(theme) {
  const dark = theme === "system" ? matchMedia("(prefers-color-scheme: dark)").matches : theme !== "light";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  S.theme = theme;
}

/* ---------------------------------------------------------------- hotkeys */
function typingIn(e) { return e.target.closest("input, textarea, select, [contenteditable]"); }
function anyOverlay() { return $$(".overlay").some((o) => !o.hidden) || !$("#lock").hidden; }
function hotkeys(e) {
  if (S.page !== "profiles" || anyOverlay()) return;
  const k = e.key.toLowerCase(), ids = [...S.selected];
  if (e.ctrlKey && k === "a" && !typingIn(e)) { e.preventDefault(); filteredProfiles().forEach((p) => S.selected.add(p.id)); renderProfiles(); return; }
  if (typingIn(e)) return;
  if (e.ctrlKey && e.key === "Enter" && ids.length) { e.preventDefault(); menuAction("start", ids); return; }
  if (e.ctrlKey && e.key === "." && ids.length) { e.preventDefault(); menuAction("stop", ids); return; }
  if (e.ctrlKey && k === "e" && ids.length) { e.preventDefault(); ids.length === 1 ? openDrawer(ids[0]) : openBulkEdit(ids); return; }
  if (e.key === "Delete" && ids.length) { e.preventDefault(); menuAction("delete", ids); return; }
  if (e.key === "Escape" && ids.length) { S.selected.clear(); renderProfiles(); }
}

/* ---------------------------------------------------------------- scenarios */
const STEP_LABEL = { goto: "Открыть адрес", click: "Кликнуть", type: "Ввести текст", press: "Нажать клавишу", select: "Выбрать в списке",
  wait: "Подождать", wait_for: "Дождаться элемента", scroll: "Прокрутить страницу", new_tab: "Новая вкладка", switch_tab: "Перейти на вкладку",
  close_tab: "Закрыть вкладку", if_exists: "Если есть элемент", else: "Иначе", repeat: "Повторить", end: "Конец блока",
  set_status: "Поставить статус", screenshot: "Скриншот", log: "Написать в статус", js: "Выполнить JavaScript", close: "Закрыть браузер" };
const STEP_ICON = { goto: "globe", click: "pointer", type: "edit", press: "terminal", select: "check", wait: "clock", wait_for: "clock", scroll: "chevrons",
  new_tab: "plus", switch_tab: "copy", close_tab: "x", if_exists: "help", else: "help", repeat: "refresh", end: "corner", set_status: "tag",
  screenshot: "scan", log: "info", js: "code", close: "stop" };
const STEP_DEFAULT = { goto: { url: "" }, click: { selector: "" }, type: { selector: "", text: "", clear: true }, press: { key: "Enter" },
  select: { selector: "", value: "" }, wait: { min: 1, max: 3 }, wait_for: { selector: "", timeout: 15 }, scroll: { percent: 100 },
  new_tab: { url: "" }, switch_tab: { index: 1 }, close_tab: {}, if_exists: { selector: "" }, else: {}, repeat: { times: 3 }, end: {},
  set_status: { status: "" }, screenshot: {}, log: { text: "" }, js: { code: "() => document.title" }, close: {} };
const SEL_PH = "#id, .class или text=Войти";
function stepFields(st, i) {
  const inp = (f, ph, cls = "") => `<input class="${cls}" data-f="${f}" value="${esc(st[f] ?? "")}" placeholder="${esc(ph)}">`;
  const num = (f, label, step = "1") => `<label class="sf-num"><span>${label}</span><input type="number" step="${step}" data-f="${f}" value="${esc(st[f] ?? "")}"></label>`;
  switch (st.type) {
    case "goto": case "new_tab": return inp("url", "https://example.com", "grow");
    case "click": case "if_exists": return inp("selector", SEL_PH, "grow");
    case "type": return `${inp("selector", SEL_PH)}${inp("text", "текст, {login}, {password}", "grow")}<label class="check-row sf-check"><input type="checkbox" data-f="clear" ${st.clear !== false ? "checked" : ""}>очистить</label>`;
    case "press": return inp("key", "Enter, Tab, Control+A");
    case "select": return `${inp("selector", SEL_PH)}${inp("value", "значение option", "grow")}`;
    case "wait": return `${num("min", "от, с", "0.5")}${num("max", "до, с", "0.5")}`;
    case "wait_for": return `${inp("selector", SEL_PH, "grow")}${num("timeout", "ждать, с")}`;
    case "scroll": return num("percent", "до, %");
    case "switch_tab": return num("index", "номер");
    case "repeat": return num("times", "раз");
    case "set_status": return `<select data-f="status">${S.statuses.map((s) => `<option ${s.name === st.status ? "selected" : ""}>${esc(s.name)}</option>`).join("")}<option value="" ${!st.status ? "selected" : ""}>без статуса</option></select>`;
    case "log": return inp("text", "текст, можно {name}", "grow");
    case "js": return `<textarea class="code-area grow" rows="2" data-f="code">${esc(st.code ?? "")}</textarea>`;
    default: return "";
  }
}
function renderSteps() {
  let depth = 0;
  const opts = Object.entries(STEP_LABEL).map(([k, v]) => `<option value="${k}">${v}</option>`).join("");
  $("#scn-steps").innerHTML = S.scn.steps.map((st, i) => {
    if (st.type === "else" || st.type === "end") depth = Math.max(0, depth - 1);
    const d = depth;
    if (st.type === "if_exists" || st.type === "repeat" || st.type === "else") depth++;
    return `<div class="step t-${st.type}" data-i="${i}" style="margin-left:${d * 22}px">
      <span class="step-n">${i + 1}</span>
      <select class="step-type" data-type>${opts.replace(`value="${st.type}"`, `value="${st.type}" selected`)}</select>
      <div class="step-fields">${stepFields(st, i)}</div>
      <div class="step-act">
        <button class="icon-btn" data-up title="Выше">${icon("up")}</button><button class="icon-btn" data-down title="Ниже">${icon("down")}</button>
        <button class="icon-btn" data-dup title="Копия">${icon("copy")}</button><button class="icon-btn" data-sdel title="Удалить">${icon("trash")}</button>
      </div></div>`;
  }).join("") || `<p class="muted small">Шагов нет. Добавьте первый шаг или запишите действия.</p>`;
  $("#scn-count").textContent = `${S.scn.steps.length} ${plural(S.scn.steps.length, "шаг", "шага", "шагов")}`;
}
async function loadScenarios() {
  S.scenarios = await call("list_scenarios");
  $("#cnt-scn").textContent = S.scenarios.length;
  if (S.page !== "scenarios") return;
  $("#scn-empty").hidden = S.scenarios.length > 0;
  $("#scn-grid").innerHTML = S.scenarios.map((s) => `<div class="scn-card" data-scn="${s.id}">
      <div class="scn-head"><div class="ext-icon">${icon("workflow")}</div><div class="grow"><b translate="no">${esc(s.name)}</b>
      <small class="muted">${s.steps.length} ${plural(s.steps.length, "шаг", "шага", "шагов")} · ${esc(ago(s.updated))}</small></div></div>
      <div class="scn-steps-preview">${s.steps.slice(0, 5).map((st) => `<span>${icon(STEP_ICON[st.type] || "info")}${esc(STEP_LABEL[st.type])}</span>`).join("")}${s.steps.length > 5 ? `<span class="faint">ещё ${s.steps.length - 5}…</span>` : ""}</div>
      <div class="scn-actions">
        <button class="btn btn-sm btn-start" data-srun>${icon("play")}На выделенных</button>
        <button class="btn btn-sm btn-ghost" data-sedit>${icon("edit")}Изменить</button>
        <button class="icon-btn" data-sdup title="Копия">${icon("copy")}</button>
        <button class="icon-btn" data-sdel2 title="Удалить">${icon("trash")}</button>
      </div></div>`).join("");
}
function openScenario(scn) {
  S.scn = JSON.parse(JSON.stringify(scn || { name: "", on_error: "stop", human: true, steps: [{ type: "goto", url: "" }] }));
  $("#scn-human").checked = !!S.scn.human;
  $("#scn-title").textContent = S.scn.id ? "Изменить сценарий" : "Новый сценарий";
  $("#scn-name").value = S.scn.name || "";
  $("#scn-onerror").value = S.scn.on_error || "stop";
  renderSteps();
  $("#scn-overlay").hidden = false;
}
async function saveScenario() {
  S.scn.name = $("#scn-name").value; S.scn.on_error = $("#scn-onerror").value; S.scn.human = $("#scn-human").checked;
  const r = await call("save_scenario", S.scn);
  if (!r.ok) { toast(r.error, "err"); return; }
  toast("Сценарий сохранён");
  closeOverlays();
  loadScenarios();
}
async function runScenario(sid, ids) {
  if (!ids.length) { toast("Выделите профили в списке профилей", "info"); return; }
  const r = await call("run_scenario", ids, sid);
  if (!r.ok) { toast(r.error, "err"); return; }
  const s = (S.scenarios || []).find((x) => x.id === sid);
  toast(`Сценарий «${s?.name || ""}»: ${ids.length} ${plural(ids.length, "профиль", "профиля", "профилей")}`, "info");
  closeOverlays();
  pollState();
}
function openRecord() {
  const running = S.profiles.filter((p) => p.state === "running");
  if (!running.length) { toast("Сначала запустите профиль, в котором будете записывать", "info"); return; }
  $("#rec-profile").innerHTML = running.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
  const sel = [...S.selected].find((id) => running.some((p) => p.id === id));
  if (sel) $("#rec-profile").value = sel;
  $("#rec-overlay").hidden = false;
}
function renderRecord(st) {
  $("#rec-banner").hidden = !st.active;
  if (st.active) $("#rec-text").innerHTML = `Запись в «<b>${esc(st.profile)}</b>»: ${st.events} ${plural(st.events, "действие", "действия", "действий")}`;
}

/* ---------------------------------------------------------------- accounts import */
async function previewAccounts() {
  const text = $("#acc-text").value;
  if (!text.trim()) { $("#acc-preview").textContent = ""; return; }
  const r = await call("parse_accounts", text, $("#acc-template").value, $("#acc-sep").value);
  if (!r.ok) { $("#acc-preview").innerHTML = `<span class="err-text">${esc(r.error)}</span>`; return; }
  const first = r.rows[0];
  $("#acc-preview").innerHTML = `<span class="ok-text">Аккаунтов: ${r.rows.length}</span>${r.bad ? ` · <span class="err-text">с ошибкой: ${r.bad} (${esc(r.errors[0])})</span>` : ""}`
    + (first ? `<br><span class="muted">Первый: ${Object.entries(first).map(([k, v]) => `${k} = ${esc(k === "password" ? "•••" : String(v).slice(0, 40))}`).join(", ")}</span>` : "");
}
async function importAccounts() {
  const data = { text: $("#acc-text").value, template: $("#acc-template").value, sep: $("#acc-sep").value, template_id: $("#acc-template-id").value,
    os: $("#acc-os").value, folder: $("#acc-folder").value.trim(), status: $("#acc-status").value };
  const r = await call("import_accounts", data);
  if (!r.ok) { toast(r.error, "err"); return; }
  closeOverlays();
  toast(`Создаю ${r.count} ${plural(r.count, "профиль", "профиля", "профилей")}${r.bad ? `, пропущено строк с ошибкой: ${r.bad}` : ""}…`, "info");
  pollState();
}

/* ---------------------------------------------------------------- schedule */
const DAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"];
const ACTION_NAME = { start: "Запуск", stop: "Остановка", script: "Скрипт", warmup: "Прогрев", scenario: "Сценарий" };
let editingTask = null;
async function loadTasks() {
  if (!S.scenarios) S.scenarios = await call("list_scenarios");
  const list = await call("list_tasks");
  $("#task-list").innerHTML = list.map((t) => {
    const days = t.days.length === 7 ? "каждый день" : t.days.length === 5 && t.days.every((d) => d < 5) ? "по будням" : t.days.map((d) => DAYS[d]).join(", ");
    const target = t.target === "all" ? "все профили" : t.target === "folder" ? `папка «${esc(t.folder)}»` : `${t.ids.length} ${plural(t.ids.length, "профиль", "профиля", "профилей")}`;
    return `<div class="task-item ${t.enabled ? "" : "off"}" data-task="${t.id}">
      <div class="task-time">${esc(t.time)}</div>
      <div class="grow"><b>${esc(t.name)}</b><small class="muted">${ACTION_NAME[t.action]}${t.action === "script" ? ` ${esc(t.script)}` : t.action === "scenario" ? ` «${esc((S.scenarios || []).find((s) => s.id === t.scenario)?.name || "удалён")}»` : ""} · ${target} · ${days}</small>
        ${t.last_run ? `<small class="faint">Последний запуск: ${esc(new Date(t.last_run).toLocaleString("ru-RU"))} · ${esc(t.last_result)}</small>` : ""}</div>
      <span class="toggle" title="${t.enabled ? "Выключить" : "Включить"}"><input type="checkbox" data-ttoggle ${t.enabled ? "checked" : ""}><i></i></span>
      <button class="icon-btn" data-trun title="Выполнить сейчас">${icon("play")}</button>
      <button class="icon-btn" data-tedit title="Изменить">${icon("edit")}</button>
      <button class="icon-btn" data-tdel title="Удалить">${icon("trash")}</button>
    </div>`;
  }).join("") || `<p class="muted small">Задач нет</p>`;
  S.tasks = list;
}
async function openTask(t = null) {
  editingTask = t;
  $("#task-title").textContent = t ? "Изменить задачу" : "Новая задача";
  $("#task-name").value = t?.name || "";
  $("#task-time").value = t?.time || "10:00";
  const days = new Set(t?.days ?? [0, 1, 2, 3, 4, 5, 6]);
  $("#task-days").innerHTML = DAYS.map((d, i) => `<label class="day"><input type="checkbox" value="${i}" ${days.has(i) ? "checked" : ""}><span>${d}</span></label>`).join("");
  $("#task-action").value = t?.action || "start";
  const scripts = await call("list_scripts");
  $("#task-script").innerHTML = scripts.map((x) => `<option value="${esc(x.name)}">${esc(x.name)}</option>`).join("") || `<option value="">Скриптов нет</option>`;
  if (t?.script) $("#task-script").value = t.script;
  S.scenarios = await call("list_scenarios");
  $("#task-scenario").innerHTML = S.scenarios.map((x) => `<option value="${x.id}">${esc(x.name)}</option>`).join("") || `<option value="">Сценариев нет</option>`;
  if (t?.scenario) $("#task-scenario").value = t.scenario;
  $("#task-target").value = t?.target || "all";
  const folders = [...new Set(S.profiles.map((p) => p.folder).filter(Boolean))].sort();
  $("#task-folder").innerHTML = folders.map((f) => `<option value="${esc(f)}">${esc(f)}</option>`).join("") || `<option value="">Папок нет</option>`;
  if (t?.folder) $("#task-folder").value = t.folder;
  const ids = new Set(t?.ids || []);
  $("#task-ids").innerHTML = S.profiles.map((p) => `<option value="${p.id}" ${ids.has(p.id) ? "selected" : ""}>${esc(p.name)}</option>`).join("");
  renderTaskForm();
  $("#task-overlay").hidden = false;
}
function renderTaskForm() {
  const act = $("#task-action").value;
  $("#task-scn-row").hidden = act !== "scenario";
  $("#task-script-row").hidden = act === "scenario";
  $("#task-script-row").style.visibility = act === "script" ? "visible" : "hidden";
  $("#task-folder-row").style.visibility = $("#task-target").value === "folder" ? "visible" : "hidden";
  $("#task-ids-row").hidden = $("#task-target").value !== "profiles";
}
async function saveTask() {
  const t = {
    id: editingTask?.id, enabled: editingTask ? editingTask.enabled : true, name: $("#task-name").value, time: $("#task-time").value,
    days: $$("#task-days input:checked").map((x) => Number(x.value)), action: $("#task-action").value, script: $("#task-script").value, scenario: $("#task-scenario").value,
    target: $("#task-target").value, folder: $("#task-folder").value, ids: [...$("#task-ids").selectedOptions].map((o) => o.value),
  };
  const r = await call("save_task", t);
  if (!r.ok) { toast(r.error, "err"); return; }
  toast("Задача сохранена");
  closeOverlays();
  loadTasks();
}

/* ---------------------------------------------------------------- events */
function bind() {
  $$(".nav-item").forEach((a) => a.addEventListener("click", () => showPage(a.dataset.page)));
  $("#btn-new").onclick = () => openDrawer(null);
  $("#btn-import-top").onclick = openImport;
  $("#btn-add-proxies").onclick = openImport;
  $("#btn-px-sources").onclick = async () => { S.sources = await call("list_proxy_sources"); openSources(); };
  $("#src-save").onclick = saveSource;
  $("#src-cancel").onclick = () => editSource(null);
  $("#src-list").addEventListener("click", async (e) => {
    const row = e.target.closest("[data-src]"); if (!row) return;
    const s = S.sources.find((x) => x.id === row.dataset.src); if (!s) return;
    if (e.target.closest("[data-srcedit]")) editSource(s);
    else if (e.target.closest("[data-srcfetch]")) {
      const b = e.target.closest("button"); b.disabled = true;
      const r = await call("fetch_proxy_source", s.id);
      toast(r.ok ? `«${s.name}»: прокси ${r.count}` : r.error, r.ok ? "ok" : "err");
      await loadProxies(); renderSources();
    } else if (e.target.closest("[data-srcdel]")) {
      const n = S.proxies.filter((x) => x.source === s.id && !x.profiles).length;
      if (!(await confirmBox(`Удалить источник «${s.name}»?`, n ? `Его прокси без профилей (${n}) тоже удалятся.` : "", "Удалить"))) return;
      await call("delete_proxy_source", s.id, true); await loadProxies(); renderSources();
    }
  });
  $("#fpr-again").onclick = () => S.fprFor && openFpReport(S.fprFor, true);
  $("#fpr-rows").addEventListener("click", (e) => { const b = e.target.closest("[data-fpfix]"); if (b) fpFix([b.dataset.fpfix]); });
  $("#fpr-sites").onclick = async () => {
    const r = await call("open_check_sites", S.fprFor);
    if (!r.ok) toast(r.error, "err"); else toast("Открываю сайты проверки в профиле", "info");
  };
  bindProxyEdit();
  bindQuickSearch();
  bindGroups();
  $("#rent-save").onclick = saveRent;
  $("#cl-kind").onchange = cloudKind;
  $("#cl-save").onclick = async () => {
    const r = await call("cloud_save", { kind: $("#cl-kind").value, path: $("#cl-path").value, user: $("#cl-user").value, pass: $("#cl-pass").value,
      secret: $("#cl-secret").value, every: +$("#cl-every").value, device: $("#cl-device").value, on_close: $("#cl-onclose").checked });
    if (!r.ok) { toast(r.error, "err"); return; }
    S.settings.cloud = r.cloud; renderCloud(r.cloud); toast(r.cloud.kind ? "Синхронизация настроена" : "Синхронизация выключена");
  };
  $("#cl-now").onclick = async () => {
    const r = await call("cloud_sync_now");
    if (!r.ok) toast(r.error, "err"); else { S.cloudBusy = true; renderCloudState({ busy: true, message: "Подключаюсь к хранилищу…" }); }
  };
  $("#mk-toggle").onchange = async (e) => {
    const on = e.target.checked;
    const pw = await promptBox(on ? "Включить шифрование мастер-паролем" : "Выключить шифрование",
      on ? "Введите пароль приложения. Если забудете его, логины, пароли, 2FA и прокси будет не восстановить." : "Введите пароль приложения",
      "", on ? "Зашифровать" : "Выключить", "password");
    if (pw === null) { e.target.checked = !on; return; }
    const r = await call("set_master_encrypt", on, pw);
    if (!r.ok) { toast(r.error, "err"); e.target.checked = !on; return; }
    toast(on ? "Данные зашифрованы мастер-паролем" : "Шифрование мастер-паролем выключено");
    loadSettings();
  };
  $("#tg-save").onclick = async () => {
    const r = await call("tg_save", { token: $("#tg-token").value.trim(), enabled: $("#tg-enabled").checked,
      notify: $$("[data-tgn]").filter((c) => c.checked).map((c) => c.dataset.tgn) });
    if (!r.ok) { toast(r.error, "err"); return; }
    toast("Telegram: сохранено"); renderTelegram(r.telegram);
  };
  $("#tg-test").onclick = async () => { const r = await call("tg_test"); toast(r.ok ? "Сообщение отправлено" : r.error, r.ok ? "ok" : "err"); };
  $("#tg-unbind").onclick = async () => { const r = await call("tg_unbind"); renderTelegram(r.telegram); };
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
    if (e.target.closest("[data-totp]")) return copyTotp(id);
    if (e.target.closest("[data-pstatus]")) { e.stopPropagation(); return menuFor === "__status" ? closeMenu() : openStatusMenu(e.target.closest("[data-pstatus]"), [id]); }
  });
  $("#profiles-table thead").addEventListener("click", (e) => {
    const th = e.target.closest("th[data-sort]"); if (!th) return;
    const k = th.dataset.sort;
    if (S.sort.key !== k) S.sort = { key: k, dir: 1 }; else if (S.sort.dir === 1) S.sort.dir = -1; else S.sort = { key: "", dir: 1 };
    renderProfiles();
  });
  bindV10();
  bindV11();
  bindV13();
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
  $("#row-menu").addEventListener("click", (e) => {
    const w = e.target.closest("[data-w]"); if (w) return arrangeWindows(w.dataset.w);
    if (e.target.closest("[data-wgroups]")) { closeMenu(); openGroups(); }
  });
  $("#row-menu").addEventListener("click", (e) => { const s = e.target.closest("[data-st]"); if (s) setStatus(s.dataset.st); });
  $("#row-menu").addEventListener("click", (e) => {
    const b = e.target.closest("[data-m]"); if (!b) return;
    const id = menuFor;
    if (b.dataset.m === "status") { e.stopPropagation(); const row = $(`tr[data-id="${id}"] [data-menu]`); closeMenu(); if (row) openStatusMenu(row, [id]); return; }
    closeMenu(); menuAction(b.dataset.m, [id]);
  });
  document.addEventListener("click", (e) => { if (!e.target.closest("#row-menu") && !e.target.closest("[data-menu]") && !e.target.closest("[data-pstatus]")) closeMenu(); });
  window.addEventListener("resize", closeMenu);
  $(".table-card").addEventListener("scroll", closeMenu);

  $("#bulkbar").addEventListener("click", async (e) => {
    if (e.target.closest("#bulk-clear")) { S.selected.clear(); S.selectedPx.clear(); renderProfiles(); if (S.page === "proxies") loadProxies(); return; }
    const b = e.target.closest("[data-bulk]"); if (!b) return;
    const a = b.dataset.bulk;
    if (a === "pxcheck") { await call("check_proxies", [...S.selectedPx]); return loadProxies(); }
    if (a === "pxrent") return openRent([...S.selectedPx]);
    if (a === "pxdelete") {
      if (await confirmBox(`Удалить ${S.selectedPx.size} ${plural(S.selectedPx.size, "прокси", "прокси", "прокси")} из списка?`, "Профили, которые их используют, сохранят свои настройки.")) {
        await call("delete_proxies", [...S.selectedPx]); S.selectedPx.clear(); loadProxies();
      }
      return;
    }
    if (a === "cookies") return openCookies([...S.selected], "import");
    if (a === "script") return openScripts([...S.selected]);
    if (a === "warmup") return menuAction("warmup", [...S.selected]);
    if (a === "status") { e.stopPropagation(); return openStatusMenu(b, [...S.selected]); }
    menuAction(a, [...S.selected]);
  });

  // drawer
  $("#drawer-tabs").addEventListener("click", (e) => { const t = e.target.closest("[data-tab]"); if (t) switchTab(t.dataset.tab); });
  $("#proxy-mode").addEventListener("click", (e) => { const b = e.target.closest("[data-mode]"); if (b) setProxyMode(b.dataset.mode); });
  $("#proxy-type").addEventListener("click", (e) => { const b = e.target.closest("[data-type]"); if (b) { S.form.proxyType = b.dataset.type; setSeg($("#proxy-type"), "type", b.dataset.type); } });
  $("#os-cards").addEventListener("click", (e) => { const b = e.target.closest("[data-os]"); if (b) setOs(b.dataset.os); });
  const params = $("[data-pane=params]");
  params.addEventListener("click", (e) => {
    const b = e.target.closest("[data-fp] [data-v]"); if (!b) return;
    S.form.fp = collectFp();
    S.form.fp[b.closest("[data-fp]").dataset.fp] = b.dataset.v;
    renderParams();
  });
  params.addEventListener("change", (e) => { if (e.target.matches("[data-fpb], [data-fpv]")) { S.form.fp = collectFp(); renderParams(); } });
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
    if (e.target.closest("[data-pxedit]")) { openProxyEdit(id); return; }
    if (e.target.closest("[data-pxdel]")) {
      if (await confirmBox("Удалить прокси из списка?", "Профили, которые его используют, сохранят свои настройки.")) { await call("delete_proxies", [id]); loadProxies(); }
    }
  });
  $("#check-all-px").addEventListener("change", (e) => { S.proxies.forEach((x) => (e.target.checked ? S.selectedPx.add(x.id) : S.selectedPx.delete(x.id))); loadProxies(); });

  // scenarios
  $("#scn-new").onclick = () => openScenario(null);
  $("#scn-record").onclick = openRecord;
  $("#rec-go").onclick = async () => { const r = await call("record_start", $("#rec-profile").value); if (!r.ok) { toast(r.error, "err"); return; } closeOverlays(); toast("Запись началась: действуйте в окне профиля", "info"); pollState(); };
  $("#rec-stop").onclick = async () => {
    const r = await call("record_stop"); pollState();
    if (!r.ok) { toast(r.error, "err"); return; }
    if (!r.steps.length) { toast("Ничего не записано", "info"); return; }
    showPage("scenarios");
    openScenario({ name: `Запись · ${r.profile}`, on_error: "stop", steps: r.steps });
  };
  $("#rec-cancel").onclick = async () => { await call("record_stop"); pollState(); toast("Запись отменена", "info"); };
  $("#scn-save").onclick = saveScenario;
  $("#scn-add").onclick = () => { S.scn.steps.push({ type: "click", ...STEP_DEFAULT.click }); renderSteps(); $("#scn-steps").lastElementChild?.scrollIntoView({ block: "nearest" }); };
  $("#scn-steps").addEventListener("change", (e) => {
    const row = e.target.closest("[data-i]"); if (!row) return;
    const st = S.scn.steps[Number(row.dataset.i)];
    if (e.target.matches("[data-type]")) { S.scn.steps[Number(row.dataset.i)] = { type: e.target.value, ...STEP_DEFAULT[e.target.value] }; renderSteps(); return; }
    const f = e.target.dataset.f; if (!f) return;
    st[f] = e.target.type === "checkbox" ? e.target.checked : e.target.type === "number" ? Number(e.target.value) : e.target.value;
  });
  $("#scn-steps").addEventListener("input", (e) => {
    const row = e.target.closest("[data-i]"); const f = e.target.dataset.f; if (!row || !f || e.target.type === "checkbox") return;
    S.scn.steps[Number(row.dataset.i)][f] = e.target.type === "number" ? Number(e.target.value) : e.target.value;
  });
  $("#scn-steps").addEventListener("click", (e) => {
    const row = e.target.closest("[data-i]"); if (!row) return;
    const i = Number(row.dataset.i), arr = S.scn.steps;
    if (e.target.closest("[data-up]") && i > 0) [arr[i - 1], arr[i]] = [arr[i], arr[i - 1]];
    else if (e.target.closest("[data-down]") && i < arr.length - 1) [arr[i + 1], arr[i]] = [arr[i], arr[i + 1]];
    else if (e.target.closest("[data-dup]")) arr.splice(i + 1, 0, JSON.parse(JSON.stringify(arr[i])));
    else if (e.target.closest("[data-sdel]")) arr.splice(i, 1);
    else return;
    renderSteps();
  });
  $("#scn-grid").addEventListener("click", async (e) => {
    const card = e.target.closest("[data-scn]"); if (!card) return;
    const s = S.scenarios.find((x) => x.id === card.dataset.scn); if (!s) return;
    if (e.target.closest("[data-srun]")) return runScenario(s.id, [...S.selected]);
    if (e.target.closest("[data-sedit]")) return openScenario(s);
    if (e.target.closest("[data-sdup]")) { await call("duplicate_scenario", s.id); return loadScenarios(); }
    if (e.target.closest("[data-sdel2]") && await confirmBox("Удалить сценарий?", s.name)) { await call("delete_scenario", s.id); loadScenarios(); }
  });
  $("#scn-run-list").addEventListener("click", (e) => { const it = e.target.closest("[data-runscn]"); if (it && e.target.closest("[data-run]")) runScenario(it.dataset.runscn, scriptsFor); });
  // accounts import
  $("#btn-import-acc").onclick = importAccounts;
  ["#acc-text", "#acc-template"].forEach((s) => $(s).addEventListener("input", () => { clearTimeout(S.accDeb); S.accDeb = setTimeout(previewAccounts, 300); }));
  $("#acc-sep").addEventListener("change", previewAccounts);

  // account tab
  $("#profile-form").totp.addEventListener("input", () => { clearTimeout(S.totpDeb); S.totpDeb = setTimeout(updateTotp, 300); });
  $("#totp-copy").onclick = async () => { const c = $("#totp-code").dataset.code; if (c && await copyText(c)) toast(`Код ${c} скопирован`); };
  $("#pw-eye").onclick = () => { const i = $("#profile-form").password; i.type = i.type === "password" ? "text" : "password"; };
  $$("[data-copyf]").forEach((b) => b.addEventListener("click", async () => { const v = $("#profile-form")[b.dataset.copyf].value; if (v && await copyText(v)) toast("Скопировано"); }));
  $("#drawer-tabs").addEventListener("click", (e) => { if (e.target.closest("[data-tab='journal']") && S.editing) loadJournal(S.editing); });
  // bulk edit
  $("#bedit-overlay").addEventListener("change", (e) => {
    const row = e.target.closest(".bedit-row");
    if (row && !e.target.matches("[data-be]")) $("[data-be]", row).checked = true;
    renderBedit();
  });
  $("#bedit-overlay").addEventListener("input", (e) => { const row = e.target.closest(".bedit-row"); if (row && e.target.matches("input:not([type=checkbox]), textarea")) { $("[data-be]", row).checked = true; renderBedit(); } });
  $("#be-colors").addEventListener("click", (e) => { const b = e.target.closest("[data-becolor]"); if (b) { beColor = b.dataset.becolor; renderBeColors(); $("[data-be=color]").checked = true; renderBedit(); } });
  $("#bedit-go").onclick = doBulkEdit;
  // statuses editor
  $("#status-edit").addEventListener("input", (e) => { const row = e.target.closest("[data-si]"); if (row && e.target.matches("[data-sname]")) S.statusDraft[row.dataset.si].name = e.target.value; });
  $("#status-edit").addEventListener("click", (e) => {
    const row = e.target.closest("[data-si]"); if (!row) return;
    const i = Number(row.dataset.si);
    if (e.target.closest("[data-scolor]")) { S.statusDraft[i].color = e.target.closest("[data-scolor]").dataset.scolor; renderStatusEdit(S.statusDraft); }
    if (e.target.closest("[data-sdel]")) { S.statusDraft.splice(i, 1); renderStatusEdit(S.statusDraft); }
  });
  $("#status-add").onclick = () => { S.statusDraft.push({ name: "", color: S.colors[1 + (S.statusDraft.length % (S.colors.length - 1))], old: "" }); renderStatusEdit(S.statusDraft); $$("#status-edit [data-sname]").at(-1).focus(); };
  $("#status-save").onclick = async () => {
    const r = await call("save_statuses", S.statusDraft);
    if (!r.ok) { toast(r.error, "err"); return; }
    S.statuses = r.statuses; renderStatusEdit(S.statuses); toast("Статусы сохранены"); loadProfiles();
  };
  // trash
  $("#trash-list").addEventListener("click", async (e) => {
    const it = e.target.closest("[data-trash]"); if (!it) return;
    if (e.target.closest("[data-trestore]")) { const r = await call("restore_trash", [it.dataset.trash]); toast(r.ok ? "Профиль восстановлен" : r.error, r.ok ? "ok" : "err"); loadProfiles(); loadSettings(); }
    if (e.target.closest("[data-tpurge]") && await confirmBox("Удалить навсегда?", "Профиль, его cookies и отпечаток будут стёрты без возможности восстановления.")) { await call("purge_trash", [it.dataset.trash]); loadSettings(); }
  });
  $("#trash-empty").onclick = async () => { if (await confirmBox("Очистить корзину?", "Все профили в корзине будут стёрты без возможности восстановления.", "Очистить")) { const r = await call("purge_trash", null); toast(`Удалено навсегда: ${r.count}`); loadSettings(); } };
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (S.theme === "system") applyTheme("system"); });
  document.addEventListener("keydown", hotkeys, true);

  // synchronizer
  $("#btn-sync").onclick = openSync;
  $("#sync-leader").onchange = renderSyncFollowers;
  $("#sync-go").onclick = startSync;
  $("#sync-stop").onclick = async () => { await call("sync_stop"); toast("Синхронизация остановлена"); pollState(); };
  $("#sync-align").onclick = async () => { const r = await call("sync_align"); toast(r.ok ? "Вкладки выравниваются" : r.error, r.ok ? "info" : "err"); };

  // windows / bulk create / schedule
  $("#btn-windows").onclick = (e) => { e.stopPropagation(); menuFor === "__windows" ? closeMenu() : openWindowsMenu(e.currentTarget); };
  $("#btn-bulk-new").onclick = openBulk;
  $("#bulk-go").onclick = doBulk;
  $("#bulk-template").onchange = () => { if ($("#bulk-template").value) bulkForm.os = ""; renderBulkForm(); };
  $("#bulk-os").addEventListener("click", (e) => { const b = e.target.closest("[data-v]"); if (b && !b.disabled) { bulkForm.os = b.dataset.v; renderBulkForm(); } });
  $("#bulk-proxy").addEventListener("click", (e) => { const b = e.target.closest("[data-v]"); if (b) { bulkForm.proxy = b.dataset.v; renderBulkForm(); } });
  $("#bulk-ptype").addEventListener("click", (e) => { const b = e.target.closest("[data-v]"); if (b) { bulkForm.ptype = b.dataset.v; renderBulkForm(); } });
  $("#task-add").onclick = () => openTask(null);
  $("#task-save").onclick = saveTask;
  $("#task-action").onchange = renderTaskForm;
  $("#task-target").onchange = renderTaskForm;
  $("#task-list").addEventListener("click", async (e) => {
    const it = e.target.closest("[data-task]"); if (!it) return;
    const t = (S.tasks || []).find((x) => x.id === it.dataset.task); if (!t) return;
    if (e.target.closest("[data-ttoggle]")) { await call("save_task", { ...t, enabled: e.target.checked }); return loadTasks(); }
    if (e.target.closest("[data-trun]")) { const r = await call("run_task_now", t.id); toast(`${t.name}: ${r.result || r.error}`, r.ok ? "info" : "err"); return loadTasks(); }
    if (e.target.closest("[data-tedit]")) return openTask(t);
    if (e.target.closest("[data-tdel]") && await confirmBox("Удалить задачу?", t.name)) { await call("delete_task", t.id); loadTasks(); }
  });

  // folders (sidebar)
  $("#folders").addEventListener("click", async (e) => {
    const a = e.target.closest("[data-folder]"); if (!a) return;
    const key = a.dataset.folder;
    if (e.target.closest("[data-frename]")) {
      e.stopPropagation();
      const name = await promptBox("Переименовать папку", "Пустое поле: удалить папку (профили останутся)", key);
      if (name === null) return;
      await call("rename_folder", key, name);
      if (S.folder === key) S.folder = name || null;
      await loadProfiles();
      return;
    }
    S.folder = S.folder === key && S.page === "profiles" ? null : key;
    if (S.page !== "profiles") { showPage("profiles"); S.folder = key; }
    renderProfiles();
  });
  // scripts
  $("#script-list").addEventListener("click", (e) => { const it = e.target.closest("[data-script]"); if (it && e.target.closest("[data-run]")) runScript(it.dataset.script); });
  $("#scripts-dir").onclick = () => call("open_scripts_dir");
  $("#btn-scripts-dir").onclick = () => call("open_scripts_dir");
  // logs
  $("#btn-logs").onclick = openLogs;
  $("#btn-logs-2").onclick = openLogs;
  $("#log-refresh").onclick = refreshLogs;
  $("#log-copy").onclick = async () => { if (await copyText($("#log-view").textContent)) toast("Лог скопирован"); };
  $("#log-clear").onclick = async () => { await call("clear_log"); refreshLogs(); };
  // settings
  $("#page-settings").addEventListener("change", (e) => { if (e.target.matches("[data-set]")) settingChanged(e.target); });
  $("#page-settings").addEventListener("input", (e) => { if (e.target.matches("textarea[data-set]")) settingChanged(e.target); });
  $("#api-token-copy").onclick = async () => { if (await copyText($("#api-token").value)) toast("Токен скопирован"); };
  $("#api-token-new").onclick = async () => {
    if (!(await confirmBox("Сгенерировать новый токен?", "Скрипты со старым токеном перестанут работать.", "Сгенерировать"))) return;
    await call("regenerate_api_token"); toast("Новый токен создан"); loadSettings();
  };
  $("#pw-save").onclick = async () => {
    const nw = $("#pw-new").value;
    if (!nw) { toast("Введите новый пароль", "err"); return; }
    const r = await call("set_password", $("#pw-old").value, nw);
    if (!r.ok) toast(r.error, "err"); else { toast("Пароль сохранён. Он понадобится при следующем запуске"); loadSettings(); }
  };
  $("#pw-remove").onclick = async () => {
    const r = await call("set_password", $("#pw-old").value, "");
    if (!r.ok) toast(r.error, "err"); else { toast("Пароль убран"); loadSettings(); }
  };
  $("#btn-lock").onclick = async () => { const r = await call("lock_now"); if (r.ok) showLock(true); };
  $("#lock-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const r = await api.unlock($("#lock-input").value);
    if (!r.ok) { $("#lock-err").textContent = r.error; $("#lock-input").select(); return; }
    const first = !S.booted;
    showLock(false);
    if (first) await bootUnlocked();
  });
  $("#backup-now").onclick = async () => { const r = await call("backup_now"); if (!r.ok) toast(r.error, "err"); else { $("#backup-state").textContent = "Создаю бэкап…"; $("#backup-now").disabled = true; } };
  $("#backup-dir").onclick = () => call("open_backups_dir");
  $("#backup-list").addEventListener("click", async (e) => {
    const it = e.target.closest("[data-backup]"); if (!it) return;
    const name = it.dataset.backup;
    if (e.target.closest("[data-restore]")) {
      if (!(await confirmBox("Восстановить из бэкапа?", "Профили из бэкапа заменят текущие с тем же ID, удалённые вернутся. Запущенные профили пропускаются. Новые профили, созданные после бэкапа, не тронутся.", "Восстановить"))) return;
      const r = await call("restore_backup", name);
      if (!r.ok) toast(r.error, "err"); else toast(`Восстановлено профилей: ${r.restored}${r.skipped ? `, пропущено запущенных: ${r.skipped}` : ""}`);
      await loadProfiles();
    }
    if (e.target.closest("[data-bdel]") && await confirmBox("Удалить бэкап?", name)) { await call("delete_backup", name); loadSettings(); }
  });
  // updates
  $("#update-check").onclick = async () => { $("#update-state").textContent = "Проверяю…"; const r = await call("check_updates"); S.updateHidden = false; renderUpdate(r.update); };
  $("#update-install").onclick = installUpdate;
  $("#update-install-2").onclick = installUpdate;
  $("#notes-install").onclick = installUpdate;
  $("#update-notes").onclick = openNotes;
  $("#update-hide").onclick = () => { S.updateHidden = true; $("#update-banner").hidden = true; };
  $("#notes-open").onclick = () => { if (S.update?.latest?.url) call("open_url", S.update.latest.url); };
  // native pickers: big files are read by Python from disk, not sent through the UI bridge
  $("#profile-drop").addEventListener("click", (e) => { if (S.native) { e.preventDefault(); pickProfiles(); } });
  $("#ext-file").closest("label").addEventListener("click", (e) => { if (S.native) { e.preventDefault(); pickExtensions(); } });

  // overlays close
  $$(".overlay").forEach((o) => {
    if (o.id === "confirm-overlay" || o.id === "prompt-overlay") return;
    o.addEventListener("mousedown", (e) => { if (e.target === o) closeOverlays(); });
    $$("[data-close]", o).forEach((b) => b.addEventListener("click", closeOverlays));
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closeMenu(); if (!$("#confirm-overlay").hidden) $("#confirm-overlay").click(); else if ($("#prompt-overlay").hidden) closeOverlays(); }
    if (e.key === "Enter" && e.ctrlKey && !$("#drawer-overlay").hidden) saveProfile();
    if ((e.ctrlKey && e.key.toLowerCase() === "n") && $("#drawer-overlay").hidden) { e.preventDefault(); openDrawer(null); }
    if ((e.ctrlKey && e.key.toLowerCase() === "f")) { e.preventDefault(); showPage("profiles"); $("#search").focus(); }
  });
}

/* ---------------------------------------------------------------- 1.5: window groups */
const GRP_LAYOUT = { grid: "сеткой", cascade: "каскадом", saved: "как запомнено", none: "без раскладки" };
async function openGroups(presetIds = null) {
  closeOverlays();
  S.groups = await call("list_groups");
  grpEdit(null, presetIds || (S.selected.size ? [...S.selected] : []));
  renderGroups();
  $("#grp-overlay").hidden = false;
}
function renderGroups() {
  const list = S.groups || [];
  $("#grp-list").innerHTML = list.map((g) => `
    <div class="grp-item" data-grp="${g.id}">${icon("layers")}
      <div class="grow"><b translate="no">${esc(g.name)}</b>
        <small class="muted">${g.ids.length} ${plural(g.ids.length, "профиль", "профиля", "профилей")} · ${esc(GRP_LAYOUT[g.layout] || "")}${g.running ? ` · ${T("открыто")} ${g.running}` : ""}</small></div>
      <button class="btn btn-sm btn-start" data-grun ${g.ids.length ? "" : "disabled"}>${icon("play")}Запустить</button>
      ${S.winLayout && g.layout !== "none" ? `<button class="icon-btn" data-garrange title="Разложить открытые окна">${icon("grid")}</button>` : ""}
      ${S.operator ? "" : `<button class="icon-btn" data-gedit title="Изменить">${icon("edit")}</button><button class="icon-btn" data-gdel title="Удалить">${icon("trash")}</button>`}
    </div>`).join("") || `<p class="muted small">Групп пока нет: выберите профили ниже и сохраните.</p>`;
  $(".grp-form").hidden = !!S.operator;
}
function grpEdit(g, ids = []) {
  S.grpEdit = g ? g.id : "";
  S.grpIds = new Set(g ? g.ids : ids);
  S.grpLayout = g ? g.layout : "grid";
  $("#grp-form-title").textContent = g ? `Изменить: ${g.name}` : "Новая группа";
  $("#grp-name").value = g ? g.name : "";
  $("#grp-filter").value = "";
  $("#grp-remember").checked = false;
  $("#grp-new").hidden = !g;
  $("#grp-remember-row").hidden = !S.winLayout;
  $("#grp-win-note").hidden = S.winLayout;
  setSeg($("#grp-layout"), "v", S.grpLayout);
  $$("#grp-layout [data-v]").forEach((b) => { b.disabled = !S.winLayout && b.dataset.v !== "none"; });
  renderGrpProfiles();
}
function renderGrpProfiles() {
  const q = $("#grp-filter").value.trim().toLowerCase();
  const rows = S.profiles.filter((p) => !q || p.name.toLowerCase().includes(q) || (p.tags || []).some((t) => t.toLowerCase().includes(q)) || String(p.num) === q);
  $("#grp-profiles").innerHTML = rows.map((p) => `<label class="check-row"><input type="checkbox" data-gp="${p.id}" ${S.grpIds.has(p.id) ? "checked" : ""}>
    <span translate="no">${esc(p.name)}</span><span class="faint">#${p.num}</span>${p.running ? `<span class="status ok"><span class="dot"></span></span>` : ""}</label>`).join("")
    || `<p class="muted small">Не найдено</p>`;
  $("#grp-count").textContent = S.grpIds.size ? `(${T("выбрано")} ${S.grpIds.size})` : "";
}
async function saveGroup() {
  const data = { id: S.grpEdit, name: $("#grp-name").value, ids: [...S.grpIds], layout: S.grpLayout, remember: $("#grp-remember").checked };
  const r = await call("save_group", data);
  if (!r.ok) { toast(r.error, "err"); return; }
  toast(S.grpEdit ? "Группа сохранена" : "Группа создана");
  S.groups = await call("list_groups");
  grpEdit(null); renderGroups();
}
function bindGroups() {
  $("#grp-save").onclick = saveGroup;
  $("#grp-new").onclick = () => grpEdit(null);
  $("#grp-filter").addEventListener("input", renderGrpProfiles);
  $("#grp-profiles").addEventListener("change", (e) => {
    const c = e.target.closest("[data-gp]"); if (!c) return;
    c.checked ? S.grpIds.add(c.dataset.gp) : S.grpIds.delete(c.dataset.gp);
    $("#grp-count").textContent = S.grpIds.size ? `(${T("выбрано")} ${S.grpIds.size})` : "";
  });
  $("#grp-layout").addEventListener("click", (e) => {
    const b = e.target.closest("[data-v]"); if (!b || b.disabled) return;
    S.grpLayout = b.dataset.v; setSeg($("#grp-layout"), "v", S.grpLayout);
  });
  $("#grp-remember").addEventListener("change", (e) => { if (e.target.checked) { S.grpLayout = "saved"; setSeg($("#grp-layout"), "v", "saved"); } });
  $("#grp-list").addEventListener("click", async (e) => {
    const it = e.target.closest("[data-grp]"); if (!it) return;
    const g = (S.groups || []).find((x) => x.id === it.dataset.grp); if (!g) return;
    if (e.target.closest("[data-grun]")) {
      const r = await call("launch_group", g.id);
      if (!r.ok) { toast(r.error, "err"); return; }
      toast(`Запускаю группу «${g.name}»: ${r.count}` + (S.winLayout && g.layout !== "none" ? `. ${T("Окна разложатся, когда все откроются")}` : ""), "info");
      closeOverlays();
    } else if (e.target.closest("[data-garrange]")) {
      const r = await call("arrange_group", g.id);
      toast(r.ok ? `Окон разложено: ${r.count}` : r.error, r.ok ? "info" : "err");
    } else if (e.target.closest("[data-gedit]")) {
      grpEdit(g);
    } else if (e.target.closest("[data-gdel]")) {
      if (!(await confirmBox(`Удалить группу «${g.name}»?`, "Профили останутся, удалится только группа."))) return;
      await call("delete_group", g.id);
      S.groups = await call("list_groups"); renderGroups();
    }
  });
}

/* ---------------------------------------------------------------- 1.5: quick search (Ctrl+K) */
const QS_PAGES = [["dash", "Обзор", "chart"], ["profiles", "Профили", "users"], ["proxies", "Прокси", "globe"],
  ["scenarios", "Сценарии", "workflow"], ["extensions", "Расширения", "puzzle"], ["settings", "Настройки", "settings"]];
function qsCommands() {
  const out = QS_PAGES.map(([page, name, ic]) => ({ kind: "cmd", icon: ic, title: name, sub: "Раздел", run: () => showPage(page) }));
  if (!S.operator) out.push({ kind: "cmd", icon: "plus", title: "Создать профиль", sub: "Ctrl+N", run: () => openDrawer(null) });
  out.push({ kind: "cmd", icon: "grid", title: "Группы окон", sub: "Запуск набора профилей", run: () => openGroups() });
  if (S.profiles.some((p) => p.running)) out.push({ kind: "cmd", icon: "stop", title: "Остановить все профили", sub: "", run: () => call("stop_all") });
  return out;
}
function qsScore(p, q) {
  const words = q.split(/\s+/).filter(Boolean);
  const hay = [p.name, `#${p.num}`, ...(p.tags || []).map((t) => `#${t}`), p.folder, p.status, p.notes,
    p.last_ip, p.proxy_info ? `${p.proxy_info.host}:${p.proxy_info.port}` : "", p.login].filter(Boolean).join(" ").toLowerCase();
  const name = p.name.toLowerCase();
  let score = 0;
  for (const w of words) {
    const i = hay.indexOf(w);
    if (i < 0) return 0;
    const n = name.indexOf(w);   // a word found in the name counts most
    score += n >= 0 ? (n === 0 || name[n - 1] === " " ? 6 : 4) : (hay[i - 1] === " " || hay[i - 1] === "#" ? 2 : 1);
  }
  if (words.length && p.name.toLowerCase().startsWith(words[0])) score += 3;
  return score + (p.running ? 0.5 : 0);
}
function qsRender() {
  const q = $("#qs-input").value.trim().toLowerCase();
  const profiles = (q
    ? S.profiles.map((p) => [qsScore(p, q), p]).filter(([sc]) => sc > 0).sort((a, b) => b[0] - a[0]).map(([, p]) => p)
    : S.profiles.filter((p) => p.last_launch || p.running).sort((a, b) => (b.running - a.running) || (b.last_launch || "").localeCompare(a.last_launch || ""))
  ).slice(0, 30);
  const cmds = qsCommands().filter((c) => !q || c.title.toLowerCase().includes(q) || T(c.title).toLowerCase().includes(q));
  S.qsItems = [...profiles.map((p) => ({ kind: "profile", p })), ...cmds];
  S.qsIndex = Math.min(S.qsIndex || 0, Math.max(0, S.qsItems.length - 1));
  const head = (t) => `<div class="qs-head">${esc(t)}</div>`;
  let html = "";
  S.qsItems.forEach((it, i) => {
    if (i === 0 && it.kind === "profile") html += head(q ? "Профили" : "Недавние профили");
    if (it.kind === "cmd" && (i === 0 || S.qsItems[i - 1].kind !== "cmd")) html += head("Команды");
    const cls = `qs-item${i === S.qsIndex ? " active" : ""}`;
    if (it.kind === "profile") {
      const p = it.p;
      const sub = [p.folder, (p.tags || []).map((t) => `#${t}`).join(" "), p.last_ip].filter(Boolean).join(" · ");
      html += `<div class="${cls}" data-qs="${i}">${icon("users")}<div class="grow"><b translate="no">${esc(p.name)}</b> <span class="faint">#${p.num}</span>
        <small class="muted" translate="no">${esc(sub)}</small></div>${p.running ? `<span class="status ok"><span class="dot"></span>Работает</span>` : ""}</div>`;
    } else {
      html += `<div class="${cls}" data-qs="${i}">${icon(it.icon)}<div class="grow"><b>${esc(it.title)}</b>${it.sub ? ` <small class="muted">${esc(it.sub)}</small>` : ""}</div></div>`;
    }
  });
  $("#qs-list").innerHTML = html || `<p class="muted qs-empty">Ничего не найдено</p>`;
  $(".qs-item.active", $("#qs-list"))?.scrollIntoView({ block: "nearest" });
}
function openQuickSearch() {
  if (!$("#lock").hidden) return;
  closeOverlays(); closeMenu();
  S.qsIndex = 0; $("#qs-input").value = "";
  $("#qs-overlay").hidden = false; qsRender();
  setTimeout(() => $("#qs-input").focus(), 20);
}
function qsRun(i, edit = false) {
  const it = S.qsItems?.[i];
  if (!it) return;
  $("#qs-overlay").hidden = true;
  if (it.kind === "cmd") { it.run(); return; }
  const p = it.p;
  if (edit) { showPage("profiles"); openDrawer(p.id); return; }
  menuAction(p.running || p.state === "queued" ? "stop" : "start", [p.id]);
}
function bindQuickSearch() {
  $("#qs-input").addEventListener("input", () => { S.qsIndex = 0; qsRender(); });
  $("#qs-input").addEventListener("keydown", (e) => {
    const n = (S.qsItems || []).length;
    if (e.key === "ArrowDown") { e.preventDefault(); S.qsIndex = n ? (S.qsIndex + 1) % n : 0; qsRender(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); S.qsIndex = n ? (S.qsIndex - 1 + n) % n : 0; qsRender(); }
    else if (e.key === "Enter") { e.preventDefault(); qsRun(S.qsIndex, e.shiftKey); }
  });
  $("#qs-list").addEventListener("click", (e) => { const it = e.target.closest("[data-qs]"); if (it) qsRun(Number(it.dataset.qs), e.shiftKey); });
  $("#qs-list").addEventListener("mousemove", (e) => {
    const it = e.target.closest("[data-qs]");
    if (!it || Number(it.dataset.qs) === S.qsIndex) return;
    S.qsIndex = Number(it.dataset.qs);
    $$(".qs-item", $("#qs-list")).forEach((x) => x.classList.toggle("active", x === it));
  });
  $("#qs-overlay").addEventListener("mousedown", (e) => { if (e.target.id === "qs-overlay") $("#qs-overlay").hidden = true; });
  $("#qs-open").addEventListener("click", (e) => { e.preventDefault(); openQuickSearch(); });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.code === "KeyK") {
      e.preventDefault(); e.stopPropagation();
      if ($("#qs-overlay").hidden) openQuickSearch(); else $("#qs-overlay").hidden = true;
    }
  }, true);
}

/* ---------------------------------------------------------------- boot */
const UI_VERSION = "1.5.0";   // must equal app/__init__.py (tests check it): a cached old UI is detected by this
/* ---------------------------------------------------------------- 1.0: custom fields, templates, table import */
async function loadMeta() {
  [S.fields, S.templates] = await Promise.all([call("list_custom_fields"), call("list_templates")]);
}
function cfShow(f, v) {
  if (v === undefined || v === "") return '<span class="faint">—</span>';
  if (f.type === "date") { const d = new Date(v + "T00:00:00"); return isNaN(d) ? esc(v) : esc(d.toLocaleDateString()); }
  if (f.type === "number") { const n = Number(v); return isNaN(n) ? esc(v) : esc(n.toLocaleString(undefined, { maximumFractionDigits: 6 })); }
  if (f.type === "url") { try { return esc(new URL(v).host); } catch (_) { return esc(v); } }
  return esc(v);
}
const CF_INPUT = { text: "text", number: "text", date: "date", url: "url" };
function renderCfInputs(values) {
  const box = $("#cf-box");
  if (!S.fields.length) {
    box.innerHTML = `<p class="hint small cf-hint">Нужны колонки вроде «Баланс» или «ID кабинета»? Добавьте свои поля в Настройках.</p>`;
    return;
  }
  box.innerHTML = `<div class="cf-title">Свои поля</div><div class="cf-grid">` + S.fields.map((f) => `
    <label class="field"><span translate="no">${esc(f.name)}</span><input data-cf="${f.id}" type="${CF_INPUT[f.type] || "text"}"
      ${f.type === "number" ? 'inputmode="decimal"' : ""} value="${esc(values[f.id] || "")}" placeholder="${f.type === "url" ? "https://" : ""}"></label>`).join("") + `</div>`;
}
function collectCf() {
  const out = {};
  $$("#cf-box [data-cf]").forEach((i) => { if (i.value.trim()) out[i.dataset.cf] = i.value.trim(); });
  return out;
}
function tplOptions(emptyText) {
  const tpls = S.templates.map((t) => `<option value="tpl:${t.id}" translate="no">${esc(t.name)}</option>`).join("");
  const profs = S.profiles.map((p) => `<option value="${p.id}" translate="no">#${p.num} ${esc(p.name)}${p.folder ? ` · ${esc(p.folder)}` : ""}</option>`).join("");
  return `<option value="">${esc(emptyText)}</option>` + (tpls ? `<optgroup label="Шаблоны">${tpls}</optgroup>` : "")
    + (profs ? `<optgroup label="Скопировать настройки профиля">${profs}</optgroup>` : "");
}
const CF_TYPES = { text: "текст", number: "число", date: "дата", url: "ссылка" };
function renderCfEdit(list) {
  S.cfDraft = list.map((f) => ({ ...f }));
  $("#cf-edit").innerHTML = S.cfDraft.length ? S.cfDraft.map((f, i) => `<div class="cf-row" data-ci="${i}">
    <input value="${esc(f.name)}" data-cfname maxlength="40" placeholder="Название поля" translate="no">
    <select data-cftype>${Object.entries(CF_TYPES).map(([k, v]) => `<option value="${k}" ${k === f.type ? "selected" : ""}>${v}</option>`).join("")}</select>
    <label class="check-row small" title="Показывать колонкой в списке профилей"><input type="checkbox" data-cftable ${f.table ? "checked" : ""}> в таблице</label>
    <button class="icon-btn" data-cfdel title="Удалить поле">${icon("trash")}</button></div>`).join("")
    : `<p class="muted small">Полей пока нет.</p>`;
}
function readCfDraft() {
  $$("#cf-edit [data-ci]").forEach((row) => {
    const f = S.cfDraft[Number(row.dataset.ci)];
    f.name = $("[data-cfname]", row).value; f.type = $("[data-cftype]", row).value; f.table = $("[data-cftable]", row).checked;
  });
}
function renderTplList() {
  const OSN = { windows: "Windows", macos: "macOS", linux: "Linux" };
  $("#tpl-list").innerHTML = S.templates.length ? S.templates.map((t) => {
    const d = t.data || {}, bits = [OSN[d.os] || "", d.folder ? `папка ${d.folder}` : "", d.status || "", (d.tags || []).length ? "# " + d.tags.join(", ") : ""].filter(Boolean);
    return `<div class="tpl-item" data-tpl="${t.id}"><span class="tpl-ico">${icon("layers")}</span><div class="grow"><b translate="no">${esc(t.name)}</b>
      <div class="small muted" translate="no">${esc(bits.join(" · ")) || "настройки по умолчанию"}</div></div>
      <button class="btn btn-ghost btn-sm" data-tpluse>${icon("plus")}Профиль</button>
      <button class="icon-btn" data-tpldel title="Удалить шаблон">${icon("trash")}</button></div>`;
  }).join("") : `<p class="muted small">Шаблонов пока нет.</p>`;
}
function applyTemplate(tid) {
  const t = S.templates.find((x) => x.id === tid);
  const name = $("#profile-form").name.value;
  openDrawer(null, "main", t ? { ...JSON.parse(JSON.stringify(t.data)), name } : { name });
  $("#f-template").value = tid;
}
async function saveAsTemplate() {
  const f = $("#profile-form");
  const cur = S.templates.find((t) => t.id === $("#f-template").value);
  const name = await promptBox("Сохранить как шаблон", "Сохранятся настройки, параметры отпечатка, папка, теги и статус. Аккаунт, прокси и свои поля не сохраняются. Шаблон с таким же названием заменится.",
    cur ? cur.name : (f.folder.value.trim() || f.name.value.trim()));
  if (!name) return;
  const r = await call("save_template", name, formData());
  if (!r.ok) { toast(r.error, "err"); return; }
  await loadMeta();
  toast(r.replaced ? `Шаблон «${name}» обновлён` : `Шаблон «${name}» сохранён`);
}

// ---- import from a table or another antidetect
async function loadTable(file) {
  if (!file) return;
  const r = await call("table_load", file.name, await readFile(file, false));
  $("#table-file").value = ""; $("#table-file2").value = "";
  if (!r.ok) { toast(r.error, "err"); return; }
  S.table = r;
  $("#table-drop").hidden = true; $("#table-box").hidden = false;
  $("#table-name").textContent = r.name;
  $("#table-count").textContent = `${r.count} ${plural(r.count, "строка", "строки", "строк")}, ${r.headers.length} ${plural(r.headers.length, "колонка", "колонки", "колонок")}`;
  renderTableMap();
  previewTable();
}
function renderTableMap() {
  const t = S.table, fields = S.fields.map((f) => f.name);
  const opts = (h) => {
    const cur = t.mapping[h] || "";
    const own = fields.map((n) => `<option value="field:${esc(n)}" ${cur === "field:" + n ? "selected" : ""}>Поле: ${esc(n)}</option>`).join("");
    const isNew = cur.startsWith("field:") && !fields.includes(cur.slice(6));
    return `<option value="">— пропустить —</option>`
      + Object.entries(t.targets).map(([k, v]) => `<option value="${k}" ${cur === k ? "selected" : ""}>${esc(v)}</option>`).join("")
      + `<optgroup label="Свои поля">${own}<option value="field:${esc(h)}" ${isNew ? "selected" : ""}>Новое поле «${esc(h)}»</option></optgroup>`;
  };
  $("#table-map").innerHTML = `<div class="map-head"><span>Колонка в файле</span><span>Пример</span><span>Куда</span></div>` + t.headers.map((h, i) => `
    <div class="map-row ${t.mapping[h] ? "on" : ""}" data-mi="${i}"><b translate="no" title="${esc(h)}">${esc(h)}</b>
      <span class="muted ellipsis" translate="no" title="${esc(t.samples[h] || "")}">${esc(t.samples[h] || "—")}</span>
      <select data-map>${opts(h)}</select></div>`).join("");
}
async function previewTable() {
  if (!S.table) return;
  const r = await call("table_preview", S.table.mapping, $("#tbl-ptype").value);
  const box = $("#table-preview");
  if (!r.ok) { box.innerHTML = `<span class="err-text">${esc(r.error)}</span>`; $("#btn-import-table").disabled = true; return; }
  $("#btn-import-table").disabled = !r.count;
  const OSN = { windows: "Windows", macos: "macOS", linux: "Linux" };
  box.innerHTML = `<div><b>Будет создано профилей: ${r.count}</b>${r.bad ? ` · <span class="err-text">пропущено строк: ${r.bad}</span>` : ""}
      ${r.unnamed ? ` · <span class="muted">без названия: ${r.unnamed} (получат «Профиль N»)</span>` : ""}</div>
    ${r.errors.length ? `<div class="small err-text">${r.errors.map(esc).join("<br>")}</div>` : ""}
    ${r.sample.length ? `<table class="mini-table"><tr><th>Название</th><th>Логин</th><th>Прокси</th><th>ОС</th><th>Папка</th><th></th></tr>${r.sample.map((x) => `<tr translate="no">
      <td>${esc(x.name || "—")}</td><td>${esc(x.login || "—")}</td><td>${esc((x.proxy || "—").replace(/\/\/[^@]*@/, "//"))}</td><td>${esc(OSN[x.os] || "—")}</td>
      <td>${esc(x.folder || "—")}</td><td class="muted">${[x.cookies ? "cookies" : "", x.fields ? `полей: ${x.fields}` : ""].filter(Boolean).join(", ")}</td></tr>`).join("")}</table>` : ""}`;
}
async function doImportTable() {
  const btn = $("#btn-import-table"); btn.disabled = true;
  try {
    const r = await call("table_import", { mapping: S.table.mapping, proxy_type: $("#tbl-ptype").value, template_id: $("#tbl-template").value,
      os: $("#tbl-os").value, folder: $("#tbl-folder").value.trim(), status: $("#tbl-status").value });
    if (!r.ok) { toast(r.error, "err"); return; }
    toast(`Создаю профили: ${r.count}${r.bad ? `, пропущено строк: ${r.bad}` : ""}`, "info");
    S.table = null; closeOverlays(); showPage("profiles");
    await loadMeta();
  } finally { btn.disabled = false; }
}
function resetTableImport() {
  S.table = null; $("#table-drop").hidden = false; $("#table-box").hidden = true; $("#btn-import-table").disabled = true;
}

function bindV10() {
  $("#f-template").onchange = (e) => applyTemplate(e.target.value);
  $("#btn-save-tpl").onclick = saveAsTemplate;
  $("#cf-add").onclick = () => { readCfDraft(); S.cfDraft.push({ name: "", type: "text", table: true }); renderCfEdit(S.cfDraft); $$("#cf-edit [data-cfname]").at(-1).focus(); };
  $("#cf-edit").addEventListener("click", (e) => {
    const row = e.target.closest("[data-ci]"); if (!row || !e.target.closest("[data-cfdel]")) return;
    readCfDraft(); S.cfDraft.splice(Number(row.dataset.ci), 1); renderCfEdit(S.cfDraft);
  });
  $("#cf-save").onclick = async () => {
    readCfDraft();
    const r = await call("save_custom_fields", S.cfDraft);
    if (!r.ok) { toast(r.error, "err"); return; }
    S.fields = r.fields; renderCfEdit(S.fields); toast("Поля сохранены"); renderProfiles();
  };
  $("#tpl-list").addEventListener("click", async (e) => {
    const it = e.target.closest("[data-tpl]"); if (!it) return;
    const t = S.templates.find((x) => x.id === it.dataset.tpl);
    if (e.target.closest("[data-tpluse]")) { showPage("profiles"); openDrawer(null, "main", JSON.parse(JSON.stringify(t.data))); $("#f-template").value = t.id; }
    if (e.target.closest("[data-tpldel]") && await confirmBox("Удалить шаблон?", `Шаблон «${t.name}» будет удалён. Профили, созданные из него, не изменятся.`)) {
      await call("delete_template", t.id); await loadMeta(); renderTplList();
    }
  });
  $("#table-file").addEventListener("change", (e) => loadTable(e.target.files[0]));
  $("#table-file2").addEventListener("change", (e) => loadTable(e.target.files[0]));
  $("#table-map").addEventListener("change", (e) => {
    const sel = e.target.closest("[data-map]"); if (!sel) return;
    const h = S.table.headers[Number(sel.closest("[data-mi]").dataset.mi)];
    if (sel.value && !sel.value.startsWith("field:")) {  // one column per target
      for (const k of Object.keys(S.table.mapping)) if (k !== h && S.table.mapping[k] === sel.value) S.table.mapping[k] = "";
    }
    S.table.mapping[h] = sel.value;
    renderTableMap(); previewTable();
  });
  $("#tbl-ptype").onchange = previewTable;
  $("#btn-import-table").onclick = doImportTable;
}

/* ---------------------------------------------------------------- 1.1: proxy rotation */
const T = (s) => s;  // text is translated by i18n.js when it lands in the DOM
async function rotPoolOptions(sel, value) {
  if (!S.sources) S.sources = await call("list_proxy_sources");
  sel.innerHTML = `<option value="">Все сохранённые прокси</option>` +
    (S.sources || []).map((s) => `<option value="src:${esc(s.id)}" translate="no">${esc(s.name || s.url || s.id)}</option>`).join("");
  sel.value = value || "";
  if (sel.value !== (value || "")) sel.value = "";
}
async function fillRotation(p) {
  $("#rot-mode").value = p.rotation || "";
  $("#rot-hours").value = p.rotation_hours || 24;
  $("#rot-country").value = p.rotation_country || "";
  await rotPoolOptions($("#rot-pool"), p.rotation_pool);
  renderRotation(p);
}
function rotationData() {
  return { rotation: $("#rot-mode").value, rotation_hours: Number($("#rot-hours").value) || 24,
    rotation_pool: $("#rot-pool").value, rotation_country: $("#rot-country").value.trim() };
}
let rotTimer = 0;
function renderRotation(p) {
  const mode = $("#rot-mode").value;
  $("#rot-hours-f").hidden = mode !== "hours";
  $("#rot-more").hidden = !mode;
  $("#rot-box").classList.toggle("on", !!mode);
  if (!mode) { $("#rot-hint").textContent = ""; return; }
  clearTimeout(rotTimer);
  rotTimer = setTimeout(async () => {
    const r = await call("rotation_pool_size", $("#rot-pool").value, $("#rot-country").value);
    const at = (p && p.rotated_at) ? ` ${T("Последняя смена:")} ${ago(p.rotated_at)}.` : "";
    $("#rot-hint").innerHTML = r.count
      ? `${T("Подходящих прокси:")} <b>${r.count}</b>. ${T("Берётся тот, что давно не использовался и не занят запущенными профилями. Нерабочие пропускаются.")}${esc(at)}`
      : `<span class="warn-text">${T("Подходящих прокси нет: добавьте прокси на странице «Прокси»")}${$("#rot-country").value.trim() ? T(" или проверьте их, чтобы узнать страну") : ""}.</span>`;
  }, 200);
}

/* ---------------------------------------------------------------- 1.1: window thumbnails */
const thumbCache = new Map();
async function getThumb(pid) {
  const c = thumbCache.get(pid);
  if (c && Date.now() - c.at < 15000) return c.r;
  const r = await call("profile_thumb", pid);
  thumbCache.set(pid, { at: Date.now(), r });
  return r;
}
let thumbHover = null;
function hideThumb() { thumbHover = null; $("#thumb-pop")?.remove(); }
async function showThumb(el, pid) {
  thumbHover = pid;
  const r = await getThumb(pid);
  if (thumbHover !== pid || !r.src) return;
  $("#thumb-pop")?.remove();
  const pop = document.createElement("div");
  pop.id = "thumb-pop"; pop.className = "thumb-pop";
  pop.innerHTML = `<img src="${r.src}" alt=""><div class="thumb-cap">${r.url ? `<span translate="no">${esc(r.url.replace(/^https?:\/\//, "").slice(0, 60))}</span>` : ""}<span>${esc(ago(r.at))}</span></div>`;
  document.body.appendChild(pop);
  const b = el.getBoundingClientRect();
  const top = Math.min(innerHeight - pop.offsetHeight - 10, Math.max(10, b.top - 20));
  pop.style.left = `${b.right + 12}px`; pop.style.top = `${top}px`;
}

/* ---------------------------------------------------------------- 1.1: overview */
S.dashDays = 14;
async function loadDash(rebuild = false) {
  const d = await call("dashboard", S.dashDays, rebuild === true);
  if (!d.ok) { $("#dash").innerHTML = `<p class="muted">${esc(d.error || "")}</p>`; return; }
  S.dash = d;
  renderDash(d);
}
const dayLabel = (iso) => { const [, m, dd] = iso.split("-"); return `${dd}.${m}`; };
function fmtBytes(n) {
  if (!n) return "0";
  const u = ["Б", "КБ", "МБ", "ГБ", "ТБ"]; let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return `${n >= 10 || i === 0 ? Math.round(n) : n.toFixed(1)} ${T(u[i])}`;
}
function barChart(id, title, days, values, cls, fmt = (v) => String(v), unit = "") {
  const max = Math.max(...values, 0);
  const total = values.reduce((a, b) => a + b, 0);
  const step = days.length > 16 ? Math.ceil(days.length / 8) : days.length > 10 ? 2 : 1;
  const bars = values.map((v, i) => `<div class="bc-col" data-tip="${esc(dayLabel(days[i]))}: ${esc(fmt(v))}${esc(unit)}">
      <div class="bc-bar ${cls}" style="height:${max ? Math.max(v ? 3 : 0, (v / max) * 100) : 0}%"></div></div>`).join("");
  const labels = days.map((d, i) => `<span>${(days.length - 1 - i) % step === 0 ? dayLabel(d) : ""}</span>`).join("");
  return `<div class="card dash-card" id="${id}">
    <div class="dash-h"><b>${T(title)}</b><span class="muted small">${T("всего")} ${esc(fmt(total))}${esc(unit)}</span></div>
    <div class="bc"><div class="bc-max faint">${esc(fmt(max))}</div><div class="bc-grid"></div><div class="bc-bars">${bars}</div></div>
    <div class="bc-x faint">${labels}</div>
    <table class="sr-only"><tr><th>${T("День")}</th><th>${T(title)}</th></tr>${days.map((d, i) => `<tr><td>${d}</td><td>${values[i]}</td></tr>`).join("")}</table>
  </div>`;
}
function kpi(label, value, sub = "", page = "", tone = "") {
  return `<div class="card kpi ${page ? "link" : ""} ${tone}" ${page ? `data-go="${page}"` : ""}><span class="kpi-l">${T(label)}</span><b class="kpi-v">${esc(value)}</b>${sub ? `<span class="kpi-s">${sub}</span>` : ""}</div>`;
}
function renderDash(d) {
  const t = d.totals, px = d.proxies;
  const maxSt = Math.max(1, ...d.by_status.map((s) => s.count));
  const proxyBar = px.total ? `<div class="seg-bar">${[["ok", px.ok], ["error", px.error], ["none", px.unchecked]].filter(([, n]) => n)
      .map(([k, n]) => `<i class="sb-${k}" style="flex:${n}" title="${n}"></i>`).join("")}</div>
    <div class="legend-row"><span><i class="lg sb-ok"></i>${T("работают")} <b>${px.ok}</b></span><span><i class="lg sb-error"></i>${T("не отвечают")} <b>${px.error}</b></span><span><i class="lg sb-none"></i>${T("не проверены")} <b>${px.unchecked}</b></span></div>` : `<p class="muted small">${T("Прокси пока нет.")}</p>`;
  const kinds = Object.entries(px.kinds || {});
  const KIND = { mobile: "мобильные", residential: "резидентные", datacenter: "серверные" };
  const thumbs = (d.live.length ? d.live : d.recent);
  $("#dash").innerHTML = `
  <div class="kpis">
    ${kpi("Профилей", t.profiles, t.new_week ? `+${t.new_week} ${T("за неделю")}` : "", "profiles")}
    ${kpi("Запущено сейчас", t.running, t.rotating ? `${T("с ротацией прокси:")} ${t.rotating}` : "")}
    ${kpi("Запусков за 7 дней", t.launches_week)}
    ${kpi("Ошибок за 7 дней", t.errors_week, "", "", t.errors_week ? "bad" : "")}
    ${kpi("Прокси работают", `${px.ok} / ${px.total}`, px.error ? `${px.error} ${T("не отвечают")}` : (t.no_proxy ? `${t.no_proxy} ${T("профилей без прокси")}` : ""), "proxies", px.error ? "warn" : "")}
    ${kpi("Трафик за 7 дней", t.traffic_week, `${T("всего:")} ${esc(t.traffic_total)}`)}
  </div>
  <div class="dash-grid">
    ${barChart("dc-launch", "Запуски по дням", d.days, d.launches, "acc")}
    ${barChart("dc-err", "Ошибки по дням", d.days, d.errors, "bad")}
    ${barChart("dc-traffic", "Трафик по дням", d.days, d.traffic, "acc", fmtBytes)}
    ${d.ban_names.length ? barChart("dc-ban", "Баны по дням", d.days, d.bans, "bad") :
      `<div class="card dash-card"><div class="dash-h"><b>${T("Баны по дням")}</b></div><p class="muted small">${T("Добавьте статус со словом «Бан» в Настройках, и здесь будет видно, сколько профилей получили его каждый день.")}</p></div>`}
  </div>
  <div class="dash-grid three">
    <div class="card dash-card"><div class="dash-h"><b>${T("Профили по статусам")}</b></div>
      <div class="hbars">${d.by_status.map((s) => `<div class="hb-row" data-status="${esc(s.name)}" title="${T("Показать профили")}">
        <span class="hb-name"><i class="lg" style="background:${s.color || "var(--faint)"}"></i><span translate="no">${esc(T(s.name))}</span></span>
        <span class="hb-track"><i style="width:${(s.count / maxSt) * 100}%;background:${s.color || "var(--faint)"}"></i></span><b>${s.count}</b></div>`).join("")}</div></div>
    <div class="card dash-card"><div class="dash-h"><b>${T("Прокси")}</b><button class="mini-link" data-go="proxies">${T("открыть")}</button></div>
      ${proxyBar}
      ${kinds.length ? `<div class="chips">${kinds.map(([k, n]) => `<span class="chip">${T(KIND[k] || k)} <b>${n}</b></span>`).join("")}</div>` : ""}
      ${px.countries.length ? `<div class="chips">${px.countries.map(([c, n]) => `<span class="chip"><span class="cc">${esc(c)}</span> ${n}</span>`).join("")}</div>` : ""}</div>
    <div class="card dash-card"><div class="dash-h"><b>${T("Больше всего трафика")}</b></div>
      ${d.top_traffic.length ? `<div class="dash-list">${d.top_traffic.map((p) => `<div class="dl-row" data-open="${p.id || p.pid}"><span class="pnum">#${p.num}</span><span class="grow" translate="no">${esc(p.name)}</span><b>${esc(p.traffic)}</b></div>`).join("")}</div>` : `<p class="muted small">${T("Трафик считается во время работы профилей.")}</p>`}</div>
  </div>
  <div class="dash-grid wide">
    <div class="card dash-card"><div class="dash-h"><b>${T(d.live.length ? "Сейчас открыты" : "Недавно открывались")}</b>${d.live.length ? `<span class="muted small">${T("снимок обновляется раз в полминуты")}</span>` : ""}</div>
      ${thumbs.length ? `<div class="thumb-grid">${thumbs.map((p) => `<div class="thumb-card" data-open="${p.pid}"><div class="thumb-img" data-thumb="${p.pid}"></div><div class="thumb-name"><span class="pnum">#${p.num}</span><span translate="no">${esc(p.name)}</span></div></div>`).join("")}</div>`
        : `<p class="muted small">${T("Запустите профили, и здесь появятся снимки их окон.")}</p>`}</div>
    <div class="card dash-card"><div class="dash-h"><b>${T("Последние ошибки")}</b></div>
      ${d.recent_errors.length ? `<div class="dash-list">${d.recent_errors.map((e) => `<div class="dl-row err" data-open="${e.pid}" data-tab="journal">${icon("alert")}<div class="grow"><div><span class="pnum">#${e.num}</span> <span translate="no">${esc(e.name)}</span> <span class="faint small">${esc(ago(e.t))}</span></div><div class="small muted">${esc(e.text)}</div></div></div>`).join("")}</div>`
        : `<p class="muted small">${icon("check")} ${T("Ошибок не было.")}</p>`}</div>
  </div>`;
  $$("#dash [data-thumb]").forEach(async (el) => {
    const r = await getThumb(el.dataset.thumb);
    if (r.src) el.style.backgroundImage = `url(${r.src})`; else el.classList.add("empty");
  });
}
function dashTip(e) {
  const col = e.target.closest?.(".bc-col");
  let tip = $("#chart-tip");
  if (!col) { if (tip) tip.hidden = true; return; }
  if (!tip) { tip = document.createElement("div"); tip.id = "chart-tip"; tip.className = "chart-tip"; document.body.appendChild(tip); }
  tip.textContent = col.dataset.tip; tip.hidden = false;
  const b = col.getBoundingClientRect();
  tip.style.left = `${Math.min(innerWidth - tip.offsetWidth - 8, Math.max(8, b.left + b.width / 2 - tip.offsetWidth / 2))}px`;
  tip.style.top = `${b.top - tip.offsetHeight - 6}px`;
}

/* ---------------------------------------------------------------- 1.2: Chromium engine */
async function chromiumInfo(force = false) {
  if (!S.chromium || force) S.chromium = await call("chromium_browsers");
  return S.chromium;
}
async function renderEngine() {
  const eng = S.form.engine || "camoufox";
  setSeg($("#engine-cards"), "engine", eng);
  const note = $("#engine-note");
  if (eng !== "chromium") { note.hidden = true; return; }
  const info = await chromiumInfo();
  if ((S.form.engine || "camoufox") !== "chromium") return;
  const b = info.browsers?.[0];
  const OS = { windows: "Windows", macos: "macOS", linux: "Linux" };
  note.hidden = false;
  note.className = `engine-note ${b ? "" : "bad"}`;
  note.innerHTML = (b
    ? `<p>${icon("check")} Откроется <b translate="no">${esc(b.name)}${b.version ? ` ${esc(b.version.split(".")[0])}` : ""}</b> с этого компьютера.</p>`
    : `<p>${icon("alert")} Chrome или Edge не найден. Установите один из них или укажите путь в Настройках.</p>`) +
    `<p class="small">Маскировка слабее, чем у Camoufox: подменяются User-Agent и client hints, экран, ядра, память, видеокарта (WebGL), шум canvas и звука, часовой пояс, язык, геолокация и WebRTC, но внимательный сайт может увидеть настоящие шрифты и рендеринг. Расширения Firefox здесь не подключаются.</p>` +
    (S.form.os !== info.host_os ? `<p class="small warn-text">${icon("alert")} ОС отпечатка отличается от этого компьютера (${OS[info.host_os]}): часть признаков выдаст настоящую ОС. Для Chromium лучше выбрать ${OS[info.host_os]}.</p>` : "");
}
function setEngine(eng) {
  S.form.engine = eng;
  renderEngine(); renderFp();
}

/* ---------------------------------------------------------------- 1.3: team work */
const OP_MENU = new Set(["check", "checkfp", "script", "warmup", "status", "journal", "copylogin", "totp", "changeip"]);
function applyOperator(on) {
  S.operator = !!on;
  document.body.classList.toggle("operator", S.operator);
  $("#op-pill").hidden = !S.operator;
  if (S.operator && ["settings", "extensions"].includes(S.page)) showPage("profiles");
  renderBulk();
}
async function loadTeam() {
  const t = await call("team_state");
  $("#tm-user").value = t.user || "";
  $("#tm-lock").checked = !!t.lock;
  $("#tm-state").innerHTML = !t.sync ? `${icon("info")} Сначала настройте синхронизацию между ПК выше: занятость профилей хранится там.`
    : t.active ? `${icon("check")} Работает: ПК <b translate="no">${esc(t.device)}</b>${t.held ? `, открыто здесь: ${t.held}` : ""}` : `Отметка занятости выключена`;
  $("#tm-pass-label").textContent = t.operator_password ? "Пароль администратора" : "Придумайте пароль администратора";
  $("#tm-chpass").hidden = !t.operator_password;
  $("#tm-new-f").hidden = true;
}
async function operatorExit() {
  const pw = await promptBox("Выход из режима оператора", "Введите пароль администратора", "", "Выйти", "password");
  if (pw === null || pw === undefined) return;
  const r = await call("operator_exit", pw);
  if (!r.ok) { toast(r.error, "err"); return; }
  applyOperator(false); toast("Режим оператора выключен"); loadProfiles();
}

function bindV13() {
  $("#ck-file").onclick = () => $("#ck-input").click();
  $("#ck-input").onchange = async (e) => {
    const file = e.target.files[0]; if (!file) return;
    $("#profile-form").cookies.value = await file.text();
    $("#ck-info").textContent = `Файл: ${file.name}`;
    e.target.value = "";
  };
  $("#op-pill").onclick = operatorExit;
  $("#tm-save").onclick = async () => {
    const r = await call("team_save", { user: $("#tm-user").value, lock: $("#tm-lock").checked });
    if (r.ok) { toast("Сохранено"); loadTeam(); }
  };
  $("#tm-operator").onclick = async () => {
    const r = await call("operator_enter", $("#tm-pass").value);
    if (!r.ok) { toast(r.error, "err"); $("#tm-pass").focus(); return; }
    $("#tm-pass").value = "";
    applyOperator(true); toast("Режим оператора включён. Выйти: кнопка внизу слева"); loadProfiles();
  };
  $("#tm-chpass").onclick = async () => {
    if ($("#tm-new-f").hidden) { $("#tm-new-f").hidden = false; $("#tm-pass-label").textContent = "Текущий пароль"; $("#tm-pass").focus(); return; }
    const r = await call("operator_password", $("#tm-pass").value, $("#tm-new").value);
    if (!r.ok) { toast(r.error, "err"); return; }
    $("#tm-pass").value = ""; $("#tm-new").value = ""; toast(r.password ? "Пароль администратора изменён" : "Пароль администратора убран"); loadTeam();
  };
}

function bindV11() {
  $("#engine-cards").addEventListener("click", (e) => { const b = e.target.closest("[data-engine]"); if (b) setEngine(b.dataset.engine); });
  ["rot-mode", "rot-pool", "rot-country"].forEach((id) => $(`#${id}`).addEventListener(id === "rot-country" ? "input" : "change",
    () => renderRotation(S.profiles.find((x) => x.id === S.editing))));
  $("#be-rot-mode").addEventListener("change", renderBedit);
  $("#dash-refresh").onclick = () => loadDash(true);
  $("#dash-range").addEventListener("click", (e) => {
    const b = e.target.closest("[data-days]"); if (!b) return;
    S.dashDays = Number(b.dataset.days); setSeg($("#dash-range"), "days", b.dataset.days); loadDash();
  });
  const dash = $("#dash");
  dash.addEventListener("mousemove", dashTip);
  dash.addEventListener("mouseleave", () => { const t = $("#chart-tip"); if (t) t.hidden = true; });
  dash.addEventListener("scroll", () => { const t = $("#chart-tip"); if (t) t.hidden = true; });
  dash.addEventListener("click", (e) => {
    const go = e.target.closest("[data-go]");
    if (go) { showPage(go.dataset.go); return; }
    const st = e.target.closest("[data-status]");
    if (st) { showPage("profiles"); $("#search").value = ""; S.search = ""; S.filter = st.dataset.status === "Без статуса" ? "all" : `st:${st.dataset.status}`; renderProfiles(); return; }
    const op = e.target.closest("[data-open]");
    if (op) { showPage("profiles"); openDrawer(op.dataset.open, op.dataset.tab || "main"); }
  });
  const body = $("#profiles-body");
  body.addEventListener("mouseover", (e) => {
    const b = e.target.closest(".os-badge"); if (!b) return;
    const row = b.closest("tr[data-id]"); if (row && thumbHover !== row.dataset.id) showThumb(b, row.dataset.id);
  });
  body.addEventListener("mouseout", (e) => { if (e.target.closest(".os-badge") && !e.relatedTarget?.closest?.(".os-badge")) hideThumb(); });
  document.addEventListener("scroll", hideThumb, true);
  setInterval(() => { if (S.page === "dash" && !document.hidden) loadDash(); }, 30000);
}

async function boot() {
  api = window.pywebview.api;
  const info = await call("app_info");
  $("#version").textContent = `v${info.version}`;
  if (info.version !== UI_VERSION) {  // WebView served a cached page from another version
    $("#stale-text").textContent = `Окно показывает интерфейс версии ${UI_VERSION}, а программа ${info.version}. Нажмите «Обновить окно», а если не поможет, перезапустите программу.`;
    $("#stale-banner").hidden = false;
    $("#stale-reload").onclick = () => { location.replace(location.pathname + "?v=" + info.version + "&t=" + Date.now()); };
  }
  S.colors = info.colors;
  S.native = !!info.native;
  S.winLayout = !!info.windows_layout;
  try { $("#tz-list").innerHTML = Intl.supportedValuesOf("timeZone").map((z) => `<option value="${z}">`).join(""); } catch (_) { /* old engine */ }
  $("#btn-data-dir").title = info.data_dir;
  applyTheme(info.theme || "dark");
  if (window.I18N && I18N.set(info.language)) { location.reload(); return; }
  S.statuses = info.statuses || [];
  if (info.locked) { showLock(true); return; }
  await bootUnlocked();
}
async function bootUnlocked() {
  S.booted = true;
  S.fpDefaults = await call("fp_defaults");
  if (!S.statuses.length) S.statuses = (await call("get_settings")).statuses || [];
  await loadMeta();
  renderSetup(await call("setup_status"));
  call("get_settings").then((st) => { $("#btn-lock").hidden = !st.password_set; renderUpdate(st.update); applyOperator(st.team?.operator); });
  await loadProfiles();
  S.proxies = await call("list_proxies");
  $("#cnt-proxies").textContent = S.proxies.length;
  renderRentSummary();
  call("list_extensions").then((x) => { $("#cnt-ext").textContent = x.length; });
  loadScenarios();
  const loop = async () => { await pollState(); setTimeout(loop, document.hidden ? 4000 : 1000); };
  loop();
}
hydrateIcons();
bind();
if (window.pywebview?.api) boot(); else window.addEventListener("pywebviewready", boot, { once: true });
