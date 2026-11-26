# bothalla UI rework — design

Date: 2026-11-26. Status: approved in conversation ("go").

## Intent
Make the Dear PyGui UI look and feel modern (clean type, new palette, motion, better info) while the bot keeps working exactly as it does now and the app stays lightweight.

## Goals
- Clean sans font (Inter) and line icons (Lucide font), replacing cq-pixel-min and Piconic.
- Darker palette: near-black background, slightly lighter cards, orange accent `#FF8A3D` replacing pink `#FF7279`. Stat colors (games teal, gold yellow, XP blue) stay.
- Main window ~340×220 (was 292×170). Settings/help keep auto-resizing to content.
- Motion: toggle knob slides, button hover fades, page fade/slide on switch, run button pulses while farming, status dot color eases.
- Session stats: runtime, XP/h, gold/h next to games/gold/XP totals.
- XP cap bar + countdown toward 13,000 XP / ~5 h, warning tint when close. Warn only.
- Status indicator: colored dot + short state label replacing the plain status bar.
- Help page Ko-fi button → `https://ko-fi.com/lusting`.

## Non-goals
- No framework switch (Dear PyGui stays; decided over pywebview/Qt for risk).
- No blur/glass effects (Dear PyGui can't).
- No change to farm logic, timings, key sequences, network detection, or settings semantics.

## Anti-goals (failure even if it looks good)
- Any widget tag core reads (`match_time`, `key_*`, `rate_limit_detect`, `max_games*`, etc.) renamed or removed → bot breaks silently.
- New runtime Python dependencies.
- Noticeable idle CPU/GPU increase.

## Constraints / facts from the code
- Core reads settings from UI widgets via `gui/interface.py` (`interface.get(tag)`), and `core/config/base.py:102` saves settings by reading dpg values. Tags are the contract.
- Farmer runs on a background thread and calls interface from there; Dear PyGui tolerates this. Animations must run on the main thread only.
- XP cap already exists: `core/farmer.py:196` uses `farmer.current_exp` and pauses at 13,000 when `rate_limit_detect` is on. The bar displays `farmer.current_exp / 13000`; existing behavior unchanged.
- `core/farmer.py:76-77` hard-codes the Piconic run glyph. Only core change: replace with `self.interface.run_button_update(False)` (same behavior).
- XP/gold numbers are the app's estimates (`core/_utils.calculate_exp/gold`), not read from the game. Rates and countdown are approximate.

## Approaches considered
1. **Restyle Dear PyGui (chosen).** Low risk, same size, animations via per-frame tweens.
2. pywebview HTML/CSS UI. Best visuals, but needs a settings store replacing widget reads, thread-safe UI updates, full rebuild, another overnight test.
3. Qt/PySide6. ~100 MB extra, strict threading, lots of animation code.

## Design decisions
- **Render loop:** replace `dpg.start_dearpygui()` in `main.py` with a manual loop that ticks a small tween helper each frame, then `dpg.render_dearpygui_frame()`.
- **Tween helper:** one small module in `gui/` that interpolates numbers/colors over a duration with ease-out; used by toggle, hover, page transitions, pulse, status dot.
- **Fonts:** bundle `res/Inter-*.ttf` and `res/lucide.ttf` (both free licenses; license files bundled alongside). Lucide glyphs are in the Private Use Area, so the icon font needs that glyph range registered.
- **Status state:** derived in `Interface.update_status` from the text core already sends (e.g. `inactive` → idle, `try disconnect`/`early disconnect` → reconnecting, `exp rate limit` → cooldown, `failed`/`not found` → error, otherwise running). Core text unchanged.
- **Session runtime:** GUI records start time when farming starts; rates = totals / runtime.
- **Theme:** new defaults in `core/config/theme.py`. Note: users with an existing `theme.cfg` keep their old colors unless it is reset.
- **Order:** main page → settings → help, app runnable after each step.

## Left to the builder
- Exact spacing, radii, durations (target 120–250 ms), Inter sizes.
- Which Lucide glyph for each button.
- Pulse style for the run button.

## Verification
- App launches with `py main.py`, all three pages render, settings save/load.
- All tags core reads still exist (grep check against `core/`).
- One live farm run on Brawlhalla before calling it done.
