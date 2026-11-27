'use strict';
// bothalla page logic. python calls bh.on(event, data); the page calls pywebview.api.<method>().

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const svg = (name, cls = 'i') =>
  `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ''}</svg>`;
const fillIcons = (root = document) => {
  $$('[data-icon]', root).forEach(el => { if (!el.querySelector('svg')) el.insertAdjacentHTML('afterbegin', svg(el.dataset.icon)); });
  $$('[data-icon-before]', root).forEach(el => { if (!el.querySelector(':scope > svg')) el.insertAdjacentHTML('afterbegin', svg(el.dataset.iconBefore)); });
};
const fmtInt = n => Math.round(n).toLocaleString('en-US');

let api = null;
const S = { settings: {}, ranges: {}, running: false, status: 'inactive', totals: { games: 0, gold: 0, exp: 0 } };

// settings, same labels/tooltips/ranges as the old ui
// ----------------------------------------------

const U = { time: ['time', 'times'], second: ['second', 'seconds'], minute: ['minute', 'minutes'], game: ['game', 'games'] };
const TABS = {
  loop: [
    { toggle: 'network_mode', icon: 'wifi', label: 'network monitoring', tip: 'use network detection instead of timers for match state' },
    { when: 'network_mode', rows: [
      { slider: 'early_dc_thresh', label: 'early disconnect threshold', unit: '%', tip: () => thresholdTip() },
      { slider: 'retry_amount', label: 'retry amount', unit: U.time, tip: 'amount to retry the disconnect / reconnect sequence before stopping' },
      { slider: 'retry_delay', label: 'retry delay', unit: U.second, tip: 'max time retry waits for network state to change before trying again' },
      { toggle: 'online_mode', icon: 'globe', label: 'online mode', tip: 'turn this on if youre using it in ffa or something!' },
      { when: 'online_mode', rows: [
        { slider: 'queue_delay', label: 'max queue time', unit: U.second, tip: 'max time the script waits in queue for until it stops' },
      ] },
    ] },
    { section: 'starting / restarting', icon: 'refresh-cw' },
    { slider: 'game_start_spam', label: 'before match spam', unit: U.time, tip: 'how many times to press going through match result screen etc' },
    { slider: 'game_load_delay', label: 'match loading wait', unit: U.second, tip: 'the time to wait for a match to load until the countdown' },
    { slider: 'game_restart_delay', label: 'after match wait', unit: U.second, tip: 'the time to wait after a match finishes before restarting' },
    { section: 'disconnect / reconnect', icon: 'wifi-off' },
    { toggle: 'open_menu_hold', icon: 'pause', label: 'hold to pause', tip: 'only works with direct input mode! must enable in brawlhalla: OPTIONS > SYSTEM SETTINGS > HOLD TO PAUSE' },
    { slider: 'disconnect_delay', label: 'disconnect menu delay', unit: 'ms', tip: 'time to wait for the menu to pop up after pressing menu key' },
    { slider: 'reconnect_delay', label: 'reconnect delay', unit: U.second, tip: 'time to wait before reconnecting to the match' },
    { slider: 'reconnect_amount', label: 'reconnect press', unit: U.time, tip: 'amount to press light attack key to rejoin the game' },
    { custom: 'reset' },
  ],
  input: [
    { custom: 'keys' },
    { toggle: 'direct_input', icon: 'keyboard', label: 'direct input mode', tip: 'wont work in background! try this if you are having issues with inputs' },
    { slider: 'keypress_hold', label: 'key hold', unit: 'ms', tip: 'average hold duration of the key' },
    { slider: 'keypress_delay', label: 'key delay', unit: 'ms', tip: 'time to wait after a key is pressed' },
  ],
  sound: [
    { toggle: 'timer_sound', icon: 'bell', label: 'timer sound', tip: 'plays a sound after the timer ends', actions: 'beep' },
    { slider: 'beep_frequency', label: 'frequency', unit: 'hz' },
    { slider: 'beep_duration', label: 'duration', unit: 'ms' },
  ],
  other: [
    { toggle: 'always_on_top', icon: 'pin', label: 'always on top', tip: 'makes this window stay on top' },
    { toggle: 'auto_launch', icon: 'rocket', label: 'launch brawlhalla with bothalla', tip: 'launches brawlhalla when you launch bothalla' },
    { slider: 'exp_multiplier', label: 'exp multiplier', unit: 'x', tip: 'for double exp events etc' },
    { toggle: 'rate_limit_detect', icon: 'gauge', label: 'rate limit detection', tip: 'detects if you are rate limited in exp/gold' },
    { when: 'rate_limit_detect', rows: [
      { toggle: 'rate_limit_wait', icon: 'hourglass', label: 'rate limit auto wait', tip: 'waits for rate limit reset and starts farming' },
      { when: 'rate_limit_wait', rows: [
        { slider: 'rate_limit_wait_time', label: 'wait', unit: U.minute, tip: 'time to wait for rate limit to reset' },
      ] },
    ] },
    { toggle: 'max_games', icon: 'flag', label: 'max games', tip: 'stops after set amount of games' },
    { when: 'max_games', rows: [
      { slider: 'max_games_amount', label: 'stop after', unit: U.game, tip: 'the amount of games to stop at' },
    ] },
    { custom: 'lobby' },
  ],
};
const UNITS = { match_time: U.minute };

const unitText = (unit, v) => Array.isArray(unit) ? `${v} ${v === 1 ? unit[0] : unit[1]}` : unit === '%' ? `${v}%` : unit === 'x' ? `x${v}` : `${v} ${unit}`;
const thresholdTip = () => {
  const m = (S.settings.match_time * S.settings.early_dc_thresh) / 100;
  return `if the match disconnects before ${Math.floor(m)}:${String(Math.floor((m % 1) * 60)).padStart(2, '0')}, assume it to be a network error and farming will stop`;
};

function rowHTML(r) {
  if (r.toggle) return `
    <label class="row" data-tip-key="${r.toggle}">
      <span class="row-icon" data-icon="${r.icon}"></span>
      <span class="row-label">${r.label}</span>
      ${r.actions === 'beep' ? `<span class="row-actions">
        <button class="tool small" data-action="beep" data-icon="volume-2" data-tip="play test sound" aria-label="play test sound"></button>
        <button class="tool small" data-action="reset-beep" data-icon="undo-2" data-tip="reset sound" aria-label="reset sound"></button></span>` : ''}
      <input type="checkbox" role="switch" class="switch" data-key="${r.toggle}" aria-label="${r.label}">
    </label>`;
  if (r.slider) return `
    <div class="row slider field" data-tip-key="${r.slider}">
      <span class="field-head"><span>${r.label}</span><output id="${r.slider}-out"></output></span>
      <input type="range" data-key="${r.slider}" aria-label="${r.label}">
    </div>`;
  if (r.when) return `<div class="reveal" data-when="${r.when}"><div class="reveal-inner">${r.rows.map(rowHTML).join('')}</div></div>`;
  if (r.section) return `<h3 class="section" data-icon-before="${r.icon}">${r.section}</h3>`;
  if (r.custom === 'reset') return `<button class="btn wide" id="reset-timings" data-icon-before="undo-2" data-tip="reset loop timings and key timings to defaults">reset timings</button>`;
  if (r.custom === 'keys') return `
    <div class="keys">
      <span></span><button class="key" data-hotkey="key_up" data-tip="change up key"></button><span></span>
      <span class="key-gap"></span>
      <div class="segment" id="menu-key" style="grid-column: span 3" data-tip="key that opens the in-game menu">
        <button data-menu="esc">esc</button><button data-menu="enter">enter</button>
      </div>
      <button class="key" data-hotkey="key_left" data-tip="change left key"></button>
      <button class="key" data-hotkey="key_down" data-tip="change down key"></button>
      <button class="key" data-hotkey="key_right" data-tip="change right key"></button>
      <span class="key-gap"></span>
      <button class="key" data-hotkey="key_throw" data-tip="change throw weapon key"></button>
      <button class="key" data-hotkey="key_light" data-tip="change light attack key"></button>
      <button class="key" data-hotkey="key_heavy" data-tip="change heavy attack key"></button>
      <span class="key-caption">move</span><span class="key-gap"></span><span class="key-caption">attacks</span>
    </div>`;
  if (r.custom === 'lobby') return `
    <details class="card">
      <summary data-icon-before="users">lobby setup (experimental) <span class="chev" data-icon="chevron-down"></span></summary>
      <div class="card-body">
        <p>always create a new custom game room before you use these setup buttons (still buggy)</p>
        <div class="lobby-buttons">
          <button class="btn" data-action="stop-setup" data-tip="stop setup">stop</button>
          <button class="btn" data-action="lobby-mini" data-tip="only game rules">mini</button>
          <button class="btn primary" data-action="lobby-full" data-tip="game rules, lobby rules, bots, handicaps">full</button>
        </div>
      </div>
    </details>`;
  return '';
}

const TIPS = {};
(function collectTips(rows) { rows.forEach(r => { if (r.tip) TIPS[r.toggle || r.slider] = r.tip; if (r.rows) collectTips(r.rows); }); })(Object.values(TABS).flat());

function renderSettings() {
  $('#panels').innerHTML = Object.entries(TABS).map(([tab, rows]) =>
    `<div class="panel" role="tabpanel" data-panel="${tab}" ${tab === 'loop' ? '' : 'hidden'}>${rows.map(rowHTML).join('')}</div>`).join('');
  fillIcons($('#panels'));
}

// syncing controls with settings
// ----------------------------------------------

function syncSetting(key) {
  const v = S.settings[key];
  $$(`[data-key="${key}"]`).forEach(el => {
    if (el.type === 'checkbox') el.checked = !!v;
    if (el.type === 'range') {
      const [lo, hi] = S.ranges[key] || [0, 100];
      el.min = lo; el.max = hi; el.step = 1;
      if (document.activeElement !== el) el.value = v;
      el.style.setProperty('--v', (el.value - lo) / ((hi - lo) || 1));
      const out = $(`#${key}-out`);
      if (out) out.textContent = unitText(UNITS[key] || findUnit(key), Number(el.value));
    }
  });
  $$(`[data-when="${key}"]`).forEach(el => el.classList.toggle('open', !!v));
  $$(`[data-hotkey="${key}"]`).forEach(el => { el.textContent = v || '—'; el.classList.toggle('empty', !v); });
  if (key === 'key_menu') {
    const seg = $('#menu-key');
    if (seg) {
      seg.style.setProperty('--i', v === 'enter' ? 1 : 0);
      $$('button', seg).forEach(b => b.setAttribute('aria-pressed', b.dataset.menu === v));
    }
  }
  if (key === 'match_time' || key === 'exp_multiplier') updateEstimate();
}
const UNIT_OF = {};
(function collectUnits(rows) { rows.forEach(r => { if (r.slider) UNIT_OF[r.slider] = r.unit; if (r.rows) collectUnits(r.rows); }); })(Object.values(TABS).flat());
const findUnit = key => UNIT_OF[key] || '';

async function setSetting(key, value) {
  try {
    S.settings[key] = await api.set_setting(key, value);
  } catch (e) {
    console.error('set_setting failed', key, e);
  }
  syncSetting(key);
}

let estimateTimer = 0;
function updateEstimate() {
  clearTimeout(estimateTimer);
  estimateTimer = setTimeout(async () => {
    const e = await api.estimate(Number($('[data-key="match_time"]').value));
    $('#match-field').dataset.tip = `about ${fmtInt(e.gold)} gold and ${fmtInt(e.exp)} xp per match (x${e.multiplier})`;
  }, 120);
}

// main page
// ----------------------------------------------

const PLAY = 'path("M8 5.5 L19 12 L19 12 L8 18.5 Z")';
const STOP = 'path("M6.5 6.5 L17.5 6.5 L17.5 17.5 L6.5 17.5 Z")';

function setRunning(on) {
  S.running = !!on;
  const run = $('#run');
  run.dataset.running = S.running;
  run.setAttribute('aria-label', S.running ? 'stop farming' : 'start farming');
  $('#morph').style.d = S.running ? STOP : PLAY;
  $('#run-label').textContent = S.running ? 'stop' : 'start';
  if (!S.running) $('#ring').style.setProperty('--progress', 0);
}

function setStatus(text, state) {
  const el = $('#status-text');
  if (text !== S.status) {
    // animate only when the wording changes, not on every timer/countdown tick ("active (12:30)" -> "(12:29)")
    const wording = s => String(s).replace(/\d+/g, '#');
    const reworded = wording(text) !== wording(S.status);
    S.status = text;
    el.textContent = text;
    el.title = text;
    if (reworded) { el.classList.remove('swap'); void el.offsetWidth; el.classList.add('swap'); }
  }
  $('#status').dataset.state = state || 'idle';
  const m = /active \((\d+):(\d+)\)/.exec(text);  // farmer: remaining match time
  if (m) {
    const total = (S.settings.match_time || 25) * 60;
    const left = Number(m[1]) * 60 + Number(m[2]);
    $('#ring').style.setProperty('--progress', Math.max(0, Math.min(1, 1 - left / total)));
  }
}

const countAnims = {};
function countTo(el, to) {
  const from = Number(el.dataset.value || 0);
  if (from === to) return;
  el.dataset.value = to;
  cancelAnimationFrame(countAnims[el.id]);
  const t0 = performance.now(), dur = 700;
  const step = now => {
    const t = Math.min(1, (now - t0) / dur), e = 1 - (1 - t) ** 3;
    el.textContent = fmtInt(from + (to - from) * e);
    if (t < 1) countAnims[el.id] = requestAnimationFrame(step);
  };
  countAnims[el.id] = requestAnimationFrame(step);
  el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump');
}
function setTotals(t) {
  S.totals = t;
  countTo($('#total-games'), t.games);
  countTo($('#total-gold'), t.gold);
  countTo($('#total-exp'), t.exp);
}

function setSession(d) {
  $('#runtime').textContent = d.runtime;
  $('#rates').textContent = d.rates;
  $('#cap-text').textContent = d.cap_text;
  $('#cap-fill').style.setProperty('--p', d.cap);
  $('#cap').classList.toggle('warn', d.warn);
}

function confirmClick(btn, ms, onConfirm, onFirst) {
  // two clicks within `ms`: first arms, second confirms
  if (btn.classList.contains('confirm')) {
    btn.classList.remove('confirm'); clearTimeout(btn._t);
    onConfirm();
    return;
  }
  btn.classList.add('confirm');
  onFirst?.();
  btn._t = setTimeout(() => { btn.classList.remove('confirm'); btn.dispatchEvent(new Event('disarm')); }, ms);
}

function setTip(el, text) { el.dataset.tip = text; el.setAttribute('aria-label', text); }

function wireMain() {
  $('#run').addEventListener('click', async () => setRunning(await api.run()));
  $('#oops').addEventListener('click', () => api.oops());
  $('#go-settings').addEventListener('click', () => go('settings'));

  const toggle = $('#toggle-window');
  toggle.addEventListener('click', async () => {
    const shown = await api.toggle_window();
    if (shown === null) return;
    toggle.innerHTML = svg(shown ? 'eye' : 'eye-off');
    setTip(toggle, shown ? 'hide brawlhalla window' : 'show brawlhalla window');
  });

  const launch = $('#launch');
  const launchIdle = async () => setTip(launch, (await api.game_running()) ? 'close brawlhalla' : 'start brawlhalla');
  launch.addEventListener('disarm', launchIdle);
  launch.addEventListener('click', async () => {
    if (launch.classList.contains('busy')) return;
    if (await api.game_running()) {
      confirmClick(launch, 2000, async () => { await api.close_game(); launchIdle(); },
        () => setTip(launch, 'click again to close brawlhalla'));
      return;
    }
    launch.classList.add('busy');
    setTip(launch, 'starting brawlhalla…');
    try { await api.launch_game(); } finally { launch.classList.remove('busy'); launchIdle(); }
  });
  launchIdle();
}

// settings page
// ----------------------------------------------

function selectTab(tab) {
  const tabs = $$('#tabs [role="tab"]');
  tabs.forEach((b, i) => {
    const on = b.dataset.tab === tab;
    b.setAttribute('aria-selected', on);
    if (on) $('#tabs').style.setProperty('--i', i);
  });
  $$('.panel').forEach(p => {
    const on = p.dataset.panel === tab;
    if (on && p.hidden) { p.hidden = false; replay(p); }
    if (!on) p.hidden = true;
  });
}

function wireSettings() {
  $$('#tabs [role="tab"]').forEach(b => b.addEventListener('click', () => selectTab(b.dataset.tab)));
  $('#go-help').addEventListener('click', () => go('help'));

  document.addEventListener('change', e => {
    const key = e.target.dataset?.key;
    if (key) setSetting(key, e.target.type === 'checkbox' ? e.target.checked : Number(e.target.value));
  });
  document.addEventListener('input', e => {
    const el = e.target;
    if (el.type !== 'range' || !el.dataset.key) return;
    const [lo, hi] = S.ranges[el.dataset.key] || [0, 100];
    el.style.setProperty('--v', (el.value - lo) / ((hi - lo) || 1));
    const out = $(`#${el.dataset.key}-out`);
    if (out) out.textContent = unitText(UNITS[el.dataset.key] || findUnit(el.dataset.key), Number(el.value));
    if (el.dataset.key === 'match_time') updateEstimate();
  });

  // hotkeys: click, then press a key (esc cancels)
  $$('[data-hotkey]').forEach(btn => btn.addEventListener('click', async () => {
    if ($('.key.listening')) return;  // enter/space while listening would otherwise re-arm the capture
    const all = [...$$('[data-hotkey]'), ...$$('#menu-key button')];
    all.forEach(b => b.disabled = true);
    btn.blur();
    btn.classList.add('listening');
    btn.textContent = 'press…';
    setTip(btn, 'waiting for key, esc to cancel');
    try {
      const changed = await api.capture_hotkey(btn.dataset.hotkey);
      Object.entries(changed).forEach(([k, v]) => {
        S.settings[k] = v; syncSetting(k);
        const el = $(`[data-hotkey="${k}"]`);
        el.classList.remove('changed'); void el.offsetWidth; el.classList.add('changed');
      });
    } finally {
      btn.classList.remove('listening');
      syncSetting(btn.dataset.hotkey);
      setTip(btn, `change ${btn.dataset.hotkey.split('_').reverse().join(' ')}`.replace('throw key', 'throw weapon key').replace('light key', 'light attack key').replace('heavy key', 'heavy attack key'));
      all.forEach(b => b.disabled = false);
    }
  }));
  $$('#menu-key button').forEach(b => b.addEventListener('click', async () => {
    S.settings.key_menu = await api.set_menu_key(b.dataset.menu);
    syncSetting('key_menu');
  }));

  document.addEventListener('click', async e => {
    const btn = e.target.closest('[data-action]');
    if (!btn) return;
    e.preventDefault();
    const act = btn.dataset.action;
    if (act === 'beep') api.beep();
    if (act === 'reset-beep') applyValues(await api.reset_beep());
    if (act === 'stop-setup') api.stop_setup();
    if (act === 'lobby-mini') api.lobby_setup('mini');
    if (act === 'lobby-full') api.lobby_setup('full');
  });

  const reset = $('#reset-timings');
  reset.addEventListener('disarm', () => { reset.lastChild.textContent = 'reset timings'; });
  reset.addEventListener('click', () => confirmClick(reset, 2000,
    async () => { reset.lastChild.textContent = 'reset timings'; applyValues(await api.reset_timings()); },
    () => { reset.lastChild.textContent = 'click again to reset'; }));
}

function applyValues(values) {
  Object.entries(values || {}).forEach(([k, v]) => { S.settings[k] = v; syncSetting(k); });
}

// help page
// ----------------------------------------------

function wireHelp() {
  document.addEventListener('click', e => {
    const a = e.target.closest('a[data-href]');
    if (a) { e.preventDefault(); api.open_url(a.dataset.href); }
  });
  const btn = $('#check-update'), text = $('#update-text'), link = $('#update-link');
  btn.addEventListener('click', async () => {
    btn.disabled = true; btn.classList.add('busy'); link.hidden = true;
    text.textContent = 'checking for updates…';
    try {
      const r = await api.check_update();
      text.textContent = r.message;
      text.classList.remove('swap'); void text.offsetWidth; text.classList.add('swap');
      if (r.available && r.url) {
        link.hidden = false; link.dataset.href = r.url;
        link.lastChild.nodeType === 3 ? (link.lastChild.textContent = `download ${r.version}`) : link.append(`download ${r.version}`);
      }
    } finally { btn.disabled = false; btn.classList.remove('busy'); }
  });
}

// navigation, window, tooltips
// ----------------------------------------------

const TITLES = { main: 'bothalla', settings: 'settings', help: 'help' };
const BACK = { settings: 'main', help: 'settings' };
let page = 'main';

function replay(el) { el.classList.remove('entering'); void el.offsetWidth; el.classList.add('entering'); }

function go(to) {
  page = to;
  $$('[data-page]').forEach(p => {
    const on = p.dataset.page === to;
    if (on && p.hidden) { p.hidden = false; replay(p); }
    if (!on) p.hidden = true;
  });
  $('#title').textContent = TITLES[to];
  $('#back').hidden = to === 'main';
  hideTip();
}

function wireWindow() {
  $('#back').addEventListener('click', () => go(BACK[page] || 'main'));
  $('#minimize').addEventListener('click', () => api.minimize());
  $('#close').addEventListener('click', () => api.close());
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && page !== 'main' && !$('.key.listening')) go(BACK[page]); });

  // the window follows the content height (frameless window = content size)
  let last = 0, frame = 0;
  new ResizeObserver(() => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      const h = Math.ceil($('#app').getBoundingClientRect().height);
      if (h !== last) { last = h; api.resize(h); }
    });
  }).observe($('#app'));
}

const tip = $('#tip');
let tipTimer = 0;
function tipText(el) {
  const k = el.dataset.tipKey;
  if (k) { const t = TIPS[k]; return typeof t === 'function' ? t() : t; }
  return el.dataset.tip;
}
function showTip(el) {
  const text = tipText(el);
  if (!text) return;
  tip.textContent = text;
  const r = el.getBoundingClientRect(), app = $('#app').getBoundingClientRect();
  tip.style.left = '0px'; tip.style.top = '0px';
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  let top = r.bottom + 6;
  if (top + th > app.bottom - 4) top = r.top - th - 6;
  tip.style.left = `${Math.max(6, Math.min(app.width - tw - 6, r.left + r.width / 2 - tw / 2))}px`;
  tip.style.top = `${Math.max(6, top)}px`;
  tip.classList.add('show');
}
function hideTip() { clearTimeout(tipTimer); tip.classList.remove('show'); }
document.addEventListener('mouseover', e => {
  const el = e.target.closest('[data-tip], [data-tip-key]');
  if (!el || el.contains(e.relatedTarget)) return;
  hideTip();
  tipTimer = setTimeout(() => showTip(el), 450);
});
document.addEventListener('mouseout', e => {
  const el = e.target.closest('[data-tip], [data-tip-key]');
  if (el && !el.contains(e.relatedTarget)) hideTip();
});
document.addEventListener('mousedown', hideTip);

// python -> page
// ----------------------------------------------

const handlers = {
  status: d => setStatus(d.text, d.state),
  run: d => setRunning(d.running),
  totals: d => setTotals(d),
  setting: d => { S.settings[d.key] = d.value; syncSetting(d.key); },
  session: d => setSession(d),
};
window.bh = { on(event, data) { try { handlers[event]?.(data); } catch (e) { console.error(event, e); } } };

async function init() {
  api = window.pywebview?.api || window.mockApi;
  const st = await api.state();
  Object.assign(S, { settings: st.settings, ranges: st.ranges });
  $('#version').textContent = `bothalla v${st.version}`;
  fillIcons();
  renderSettings();
  Object.keys(S.settings).forEach(syncSetting);
  setRunning(st.running);
  setStatus(st.status, st.state);
  setTotals(st.totals);
  wireMain(); wireSettings(); wireHelp(); wireWindow();
  fillIcons();
  window.bh.ready = true;
  api.ready?.();
}

let started = false;
const start = () => { if (!started) { started = true; init(); } };
if (window.mockApi) start();  // browser preview (index.html?mock)
else if (window.pywebview?.api) start();
else window.addEventListener('pywebviewready', start, { once: true });
