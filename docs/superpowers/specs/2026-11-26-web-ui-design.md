# bothalla web UI (pywebview) — design

Date: 2026-11-26. Replaces the Dear PyGui UI and the `ui-rework` restyle.

## Intent
A UI that looks and moves like a modern app (hover on everything, morphs, transitions), built with HTML/CSS in a pywebview window, while every bot feature keeps working exactly as today.

## Goals
- Same features as now: run/stop, match length, retry dc/rc, hide/show game window, launch/close game, totals, status, all 32 settings over 4 tabs (loop, input, sound, other), hotkey capture, esc/enter menu key, beep test/reset, always on top, auto launch, rate limit + auto wait, max games, lobby setup (stop/mini/full), help (instructions, faq, links, update check), settings persist in `data/settings.cfg`.
- Kept from the approved restyle: original prawl palette (grey + pink `#FF7279`), Inter, Lucide icons, status dot, session runtime, xp/h + gold/h, xp cap bar (warn only), Ko-fi link to `https://ko-fi.com/lusting`.
- New: frameless window with own titlebar; run button is a ring showing the current match's progress (parsed from the `active (m:ss)` status core already sends) with a play→stop shape morph; icons on every setting row, header and stat.
- Motion: hover states on every control, press feedback, page and tab transitions (fade + 8 px slide), status text cross-fade, pulsing dot while farming, counting/bumping totals, slider thumb grow, window height animating to each page. All CSS; `prefers-reduced-motion` turns it off.

## Non-goals
- No change to farm logic (`core/farmer.py`, `core/input/`, `core/network.py`, `core/process.py`).
- No JS framework, no build step, no CDN (works offline).

## Anti-goals (failure even if it looks great)
- Any setting core reads returning a different value or type than today.
- A UI call from the farmer thread crashing or blocking the bot.
- Settings not saved on close, game window left hidden, keys left held.

## Constraints / facts
- Core's whole UI contract: `interface.get(<setting key>)` (32 keys, all in `SettingsConfig.DEFAULTS`), `configure('total_games'|'total_gold'|'total_exp', label=n)`, `run_button_update(bool)`, `update_status(text)`. Setting keys are unique across sections.
- `core/config/base.py` `save_all` currently reads Dear PyGui; becomes a plain `save()` of the settings data.
- pywebview 6.2.1 + pythonnet 3.2.1 install and run on the user's Python 3.14 (spike: window opens on Edge WebView2, JS→Python calls work, a background thread can update the page).
- Cost: RAM ~100–150 MB (WebView2) vs ~50 MB now. Requires the WebView2 runtime (built into Windows 11).

## Approaches considered
1. **pywebview + HTML/CSS (chosen by user).**
2. Qt Quick/QML: good animation, ~100 MB, stricter threading.
3. Stay on Dear PyGui: ~80% of the motion, no blur/text animation.

## Design
- `web/`: `index.html`, `style.css`, `app.js`, `icons.js` (Lucide SVGs, generated), Inter fonts. Served by pywebview's built-in local server.
- `ui/` (replaces `gui/`):
  - `interface.py`: same method names core calls. `get(key)` reads the setting from `config.settings`; stats/status/run state go into a state dict and are pushed to the page. Pushes from any thread go through one `push(event, data)` that calls `window.evaluate_js` (thread-safe in pywebview); never blocks core.
  - `api.py`: the `js_api` class. One method per user action (run, oops, toggle_window, launch, set_setting, capture_hotkey, beep, reset_timings, lobby_setup, check_update, resize, minimize, close). Logic ported from today's callbacks.
  - `app.py`: creates the frameless window (340 px wide, on_top from settings), wires `on_exit` behavior (save settings, stop farmer, release keys, show game window), auto-launch.
- Session runtime, rates, xp cap and status classification: reuse the tested `session.py` / `status.py` logic, moved to `ui/`.
- Dependencies: add `pywebview`; remove `dearpygui` and `pywinstyles`.
- Old bugs fixed while porting: "reset general settings" resets the real timing keys to their defaults; the "enter" menu key shows as selected on startup.

## Verification
- Python tests: every key core reads exists in settings; `Interface` returns the same values/types as settings; each `Api` action with a fake window (start with no game → error status, set_setting persists after save/reload, hotkey conflict clears the other key); pushes from a background thread.
- Screenshots of every page/tab via Playwright on the same HTML.
- `py main.py` launch; user does one live farm run before merge.

## Left to the builder
Exact spacing, durations (120–400 ms), icon per setting, copy of tooltips (kept from today where it exists).
