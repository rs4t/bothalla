import math
import dearpygui.dearpygui as dpg
from ..base import BaseView
from ... import icons
from ...anim import lerp_color
from ...status import STATE_COLORS, classify_status
from ...session import SessionClock, cap_eta_s, cap_fraction, format_hms, format_short, rates

W = 300          # content width: 340 viewport is ~324 client px on windows, minus 2 * 12 padding
RUN_W = 84       # big run button width
GAP = 6          # matches theme ItemSpacing
LEFT_W = W - RUN_W - GAP
ICON_W = (LEFT_W - 3 * GAP) // 4
BAR_H = 6


class MainView(BaseView):
    def build(self):
        with dpg.group(tag='main_group', show=True):
            self.add_status_row()

            with dpg.group(horizontal=True):
                with dpg.group():
                    # match time slider
                    self.add_slider_text(
                        tag='match_time',
                        width=LEFT_W, height=26,
                        min_value=1, max_value=25,
                        default_value=int(self.config.settings.get('timings', 'match_time')),
                        callback=self.callbacks.update_estimate,
                        user_data=('', ' minute', ['match_time', 'match_time_2'])
                    )
                    with dpg.tooltip(dpg.last_item()):
                        dpg.add_text('', tag='estimated_values')
                        self.callbacks.update_estimate(None, self.config.settings.get('timings', 'match_time'))

                    # icon buttons
                    with dpg.group(horizontal=True):
                        self._icon_button(icons.SETTINGS, 'settings', self.callbacks.show_settings_group)
                        self._icon_button(icons.RETRY, 'retry dc / rc (oops)', self.callbacks.oops_button)
                        self._icon_button(icons.EYE, 'hide brawlhalla window', self.callbacks.toggle_button, tag='toggle_button')
                        self._icon_button(icons.POWER, 'start brawlhalla', self.callbacks.launch_button, tag='launch_button')

                # big run button
                dpg.add_button(label=icons.PLAY, tag='run_button', width=RUN_W, height=26 + GAP + 32, callback=self.callbacks.run_button)
                dpg.bind_item_font(dpg.last_item(), self.icon_font)
                self._run_button_motion()
                with dpg.tooltip(dpg.last_item()):
                    dpg.add_text('start', tag='run_button_tooltip')

            # totals: core sets these labels to plain numbers
            chip_w = (W - 2 * GAP) // 3
            with dpg.group(horizontal=True):
                for tag, theme, tip in (('total_games', '__gameTextTheme', 'total games'),
                                        ('total_gold', '__goldTextTheme', 'total gold'),
                                        ('total_exp', '__expTextTheme', 'total exp')):
                    dpg.add_button(label='0', width=chip_w, height=22, tag=tag)
                    dpg.bind_item_theme(dpg.last_item(), theme)
                    with dpg.tooltip(dpg.last_item()):
                        dpg.add_text(tip)

            self.add_session_row()

    def _icon_button(self, icon, tip, callback, tag=None):
        kwargs = {'tag': tag} if tag else {}
        dpg.add_button(label=icon, width=ICON_W, height=32, callback=callback, **kwargs)
        dpg.bind_item_font(dpg.last_item(), self.icon_font)
        self.hover_fade(dpg.last_item())
        with dpg.tooltip(dpg.last_item()):
            dpg.add_text(tip, tag=f'{tag}_tooltip' if tag else 0)

    # status: dot + text on the left, session runtime on the right
    # ----------------------------------------------

    def add_status_row(self):
        with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchProp, width=W):
            dpg.bind_item_theme(dpg.last_item(), '__layoutTableTheme')
            dpg.add_table_column(width_fixed=True, init_width_or_weight=14)
            dpg.add_table_column(width_stretch=True)
            dpg.add_table_column(width_fixed=True)
            with dpg.table_row():
                with dpg.drawlist(width=10, height=20):
                    dot = dpg.draw_circle([5, 10], 4, fill=STATE_COLORS['idle'], color=[0, 0, 0, 0])
                dpg.add_text('inactive', tag='farm_status')
                dpg.add_text('0:00:00', tag='session_time', color=self.config.theme.get_col('colors', 'text_primary_disabled'))
                dpg.bind_item_font(dpg.last_item(), self.bold_font)
        if not self.gui:
            return
        shown = {'state': 'idle', 'color': STATE_COLORS['idle']}

        def set_color(color):
            shown['color'] = color
            dpg.configure_item(dot, fill=color)

        def hook(now):
            state = classify_status(self.interface.status_text, bool(self.gui.farmer.running))
            if state != shown['state']:
                shown['state'] = state
                self.animator.animate('status-dot', shown['color'], STATE_COLORS[state], 0.25, set_color)

        self.gui.frame_hooks.append(hook)

    # run button: accent color, brighter on hover, slow pulse while farming
    # ----------------------------------------------

    def _run_button_motion(self):
        base = self.config.theme.get_col('colors', 'active')
        bright = self.config.theme.get_col('colors', 'active_hover')
        glow = lerp_color(base, [255, 255, 255, 255], 0.25)
        with dpg.theme() as theme:
            with dpg.theme_component(dpg.mvButton):
                cols = [dpg.add_theme_color(c, base) for c in (dpg.mvThemeCol_Button, dpg.mvThemeCol_ButtonHovered)]
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, self.config.theme.get_col('colors', 'hover_extra'))
                dpg.add_theme_color(dpg.mvThemeCol_Text, [255, 255, 255, 255])
        dpg.bind_item_theme('run_button', theme)
        if not self.gui:
            return

        def hook(now):
            if self.gui.farmer.running:
                t = (math.sin(now * 2 * math.pi / 1.6) + 1) / 2
                color = lerp_color(base, glow, t)
            else:
                color = bright if dpg.is_item_hovered('run_button') else base
            for c in cols:
                dpg.set_value(c, color)

        self.gui.frame_hooks.append(hook)

    # rates + xp cap bar, refreshed once a second
    # ----------------------------------------------

    def add_session_row(self):
        dim = self.config.theme.get_col('colors', 'text_primary_disabled')
        with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchProp, width=W):
            dpg.bind_item_theme(dpg.last_item(), '__layoutTableTheme')
            dpg.add_table_column(width_stretch=True)
            dpg.add_table_column(width_fixed=True)
            with dpg.table_row():
                dpg.add_text('- xp/h  - gold/h', tag='rates_text', color=dim)
                dpg.add_text('xp cap 0%', tag='cap_text', color=dim)
                with dpg.tooltip(dpg.last_item()):
                    dpg.add_text('brawlhalla stops giving xp at ~13,000 per session.\n'
                                 'turn on rate limit detect in settings to wait it out automatically.')
        track = self.config.theme.get_col('colors', 'bg_secondary')
        with dpg.drawlist(width=W, height=BAR_H):
            dpg.draw_rectangle([0, 0], [W, BAR_H], fill=track, color=[0, 0, 0, 0], rounding=BAR_H / 2)
            fill = dpg.draw_rectangle([0, 0], [0, BAR_H], fill=self.config.theme.get_col('colors', 'stats_exp'),
                                      color=[0, 0, 0, 0], rounding=BAR_H / 2)
        if not self.gui:
            return
        clock = SessionClock()
        state = {'next': 0.0, 'frac': 0.0}
        exp_col = self.config.theme.get_col('colors', 'stats_exp')
        warn_col = self.config.theme.get_col('colors', 'active')

        def set_frac(frac):
            state['frac'] = frac
            dpg.configure_item(fill, pmax=[W * frac, BAR_H])

        def hook(now):
            farmer = self.gui.farmer
            (clock.start if farmer.running else clock.stop)(now)
            if now < state['next']:
                return
            state['next'] = now + 1.0
            elapsed = clock.elapsed(now)
            xp_h, gold_h = rates(farmer.total_exp, farmer.total_gold, elapsed)
            frac = cap_fraction(farmer.current_exp)
            eta = cap_eta_s(farmer.current_exp, xp_h)
            dpg.set_value('session_time', format_hms(elapsed))
            dpg.set_value('rates_text', f'{format_short(xp_h)} xp/h  {format_short(gold_h)} gold/h' if elapsed >= 60 else '- xp/h  - gold/h')
            dpg.set_value('cap_text', f'xp cap {int(frac * 100)}%' + (f' · {format_hms(eta)[:-3]}' if eta and frac < 1 else ''))
            dpg.configure_item(fill, fill=warn_col if frac >= 0.85 else exp_col)
            if abs(frac - state['frac']) > 1e-4:
                self.animator.animate('cap-bar', state['frac'], frac, 0.4, set_frac)

        self.gui.frame_hooks.append(hook)
