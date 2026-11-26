/* common.js: shared helpers for all pages */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
function debounce(fn, ms = 500) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

const ICONS = {
  grid: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
  home: '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
  sliders: '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
  cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/>',
  list: '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>',
  branch: '<line x1="6" y1="3" x2="6" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
  zap: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
  flask: '<path d="M9 3h6"/><path d="M10 3v6L4 19a2 2 0 0 0 2 3h12a2 2 0 0 0 2-3l-6-10V3"/>',
  play: '<polygon points="5 3 19 12 5 21 5 3"/>',
  bulb: '<path d="M9 18h6"/><path d="M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12c1 1 1 2 1 3h6c0-1 0-2 1-3a7 7 0 0 0-4-12z"/>',
  fan: '<circle cx="12" cy="12" r="2"/><path d="M12 10c0-4 1-7 4-7 2 0 3 2 2 4-1 2-3 3-6 3z"/><path d="M14 12c4 0 7 1 7 4 0 2-2 3-4 2-2-1-3-3-3-6z"/><path d="M12 14c0 4-1 7-4 7-2 0-3-2-2-4 1-2 3-3 6-3z"/><path d="M10 12c-4 0-7-1-7-4 0-2 2-3 4-2 2 1 3 3 3 6z"/>',
  snow: '<line x1="12" y1="2" x2="12" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/><line x1="5" y1="5" x2="19" y2="19"/><line x1="19" y1="5" x2="5" y2="19"/>',
  thermo: '<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>',
  user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  alert: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  refresh: '<polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>',
  menu: '<line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/>',
  door: '<path d="M3 21h18"/><path d="M6 21V3h12v18"/><circle cx="15" cy="12" r="1"/>',
  eye: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
  db: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>',
  x: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
  arrow: '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>'
};
function icon(n, s = 18) {
  return `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[n] || ''}</svg>`;
}
function esc(v) {
  return String(v === null || v === undefined ? '' : v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function fmtVal(v) { if (v === true) return 'TRUE'; if (v === false) return 'FALSE'; return String(v); }

const AGENT_META = {
  lighting: { short: 'Lighting', color: '#22d3ee', icon: 'bulb' },
  climate: { short: 'Climate', color: '#3b82f6', icon: 'thermo' },
  security: { short: 'Security', color: '#fb7185', icon: 'shield' },
  energy: { short: 'Energy', color: '#34d399', icon: 'zap' },
  coordinator: { short: 'Coordinator', color: '#8b5cf6', icon: 'cpu' }
};
function agentColor(k) { return (AGENT_META[k] || { color: '#8fa0c4' }).color; }
function agentChip(key, name) {
  const m = AGENT_META[key] || { color: '#8fa0c4', short: key, icon: 'cpu' };
  return `<span class="chip" style="--c:${m.color}">${icon(m.icon, 13)} ${esc(name || m.short)}</span>`;
}
function badge(text, cls = '') { return `<span class="badge ${cls}">${esc(text)}</span>`; }
function kindBadge(k) {
  const map = { decision: 'blue', action: 'blue', alert: 'red', user: 'violet', sensor: 'cyan', system: 'gray', recommendation: 'green' };
  return badge(k, map[k] || 'gray');
}
function secClass(s) { return { ALERT: 'red', WARNING: 'amber', SECURE: 'green' }[s] || 'gray'; }
function devIcon(t) { return { light: 'bulb', fan: 'fan', ac: 'snow' }[t] || 'zap'; }
function statCard(label, value, sub, ic, color) {
  return `<div class="card stat" style="--c:${color}"><div class="stat-ic">${icon(ic, 20)}</div><div><div class="stat-label">${esc(label)}</div><div class="stat-value">${value}</div><div class="stat-sub">${sub || ''}</div></div></div>`;
}

function toast(msg, type = 'info', ms = 4200) {
  const box = $('#toasts'); if (!box) return;
  const el = document.createElement('div');
  el.className = 'toast ' + type;
  el.innerHTML = `<span class="ti">${icon(type === 'error' ? 'alert' : type === 'success' ? 'check' : 'zap', 16)}</span><span>${esc(msg)}</span>`;
  box.appendChild(el);
  setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 300); }, ms);
}

async function api(path, method = 'GET', body) {
  const opt = { method, headers: {} };
  if (method !== 'GET') { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body || {}); }
  let res;
  try { res = await fetch(path, opt); }
  catch (e) { toast('Server se connection nahi ho raha. Kya "python app.py" chal raha hai?', 'error'); throw e; }
  let json;
  try { json = await res.json(); } catch (e) { toast('Server ne invalid response diya.', 'error'); throw e; }
  if (!json.ok) { toast(json.error || 'Request failed', 'error'); throw new Error(json.error || 'Request failed'); }
  return json.data;
}

function updateChrome(s) {
  const p = $('#sec-pill');
  if (p) { p.className = 'pill ' + secClass(s.security_status); p.innerHTML = `${icon('shield', 14)} ${esc(s.security_status)}`; }
  const w = $('#power-pill');
  if (w) w.innerHTML = `${icon('zap', 14)} ${s.total_power_w} W`;
}
async function refreshChrome() {
  if (!$('#sec-pill')) return;
  try { const r = await fetch('/api/state'); const j = await r.json(); if (j.ok) updateChrome(j.data.stats); } catch (e) { /* ignore */ }
}

async function runAutomation(facts, btn) {
  if (btn) { btn.disabled = true; btn.classList.add('loading'); }
  try {
    const r = await api('/api/run', 'POST', facts ? { facts: facts } : {});
    const s = r.summary;
    toast(`Automation complete: ${s.rules_fired} rule(s) fired, ${s.actions_applied} action(s) applied, ${s.suppressed} suppressed, ${s.alerts} alert(s).`, 'success');
    if (window.pageRefresh) await window.pageRefresh(r);
    refreshChrome();
    return r;
  } catch (e) { return null; }
  finally { if (btn) { btn.disabled = false; btn.classList.remove('loading'); } }
}

document.addEventListener('DOMContentLoaded', () => {
  $$('[data-icon]').forEach(el => { el.innerHTML = icon(el.dataset.icon, +el.dataset.size || 18); });
  const mb = $('#menu-btn'); if (mb) mb.onclick = () => $('#sidebar').classList.toggle('open');
  const gr = $('#global-run'); if (gr) gr.onclick = () => runAutomation(null, gr);
  refreshChrome();
});