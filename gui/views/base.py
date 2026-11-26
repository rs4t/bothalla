import dearpygui.dearpygui as dpg
import webbrowser
from .. import icons
from ..widgets import ToggleSwitch, TextSlider, Separator

class BaseView:
    def __init__(self, config, interface, callbacks, fonts, gui=None):
        self.gui = gui
        self.animator = gui.animator if gui else None
        self.config = config
        self.interface = interface
        self.callbacks = callbacks
        self.icon_font = fonts[1]
        self.bold_font = fonts[2]
        self.big_font = fonts[3]

    def add_separator(self, width=260, height=4, rounding=1.0):
        return Separator(
            width=width,
            height=height,
            rounding=rounding,
            config=self.config
        )

    def add_toggle(self, label:str='', tag=None, default_value:bool=False, width:int=260, height:int=20, rounding:float=0.4, callback=None, user_data=None):
        switch = ToggleSwitch(
            label=label,
            tag=tag,
            default_value=default_value,
            width=width,
            height=height,
            rounding=rounding,
            callback=callback,
            user_data=user_data,
            config=self.config,
            animator=self.animator
        )
        return switch

    def hover_fade(self, item, base=None, hover=None, duration=0.15):
        """give a button its own theme whose background eases between base and hover colors"""
        base = list(base or self.config.theme.get_col('colors', 'bg_secondary'))
        hover = list(hover or self.config.theme.get_col('colors', 'hover_extra'))
        with dpg.theme() as theme:
            with dpg.theme_component(dpg.mvButton):
                cols = [dpg.add_theme_color(c, base) for c in (dpg.mvThemeCol_Button, dpg.mvThemeCol_ButtonHovered)]
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, self.config.theme.get_col('colors', 'active'))
        dpg.bind_item_theme(item, theme)
        if not self.gui:
            return theme
        state = {'hovered': False, 'color': base}

        def set_color(color):
            state['color'] = color
            for c in cols:
                dpg.set_value(c, color)

        def hook(now):
            hovered = dpg.is_item_hovered(item)
            if hovered != state['hovered']:
                state['hovered'] = hovered
                self.animator.animate(f'hover-{item}', state['color'], hover if hovered else base, duration, set_color)

        self.gui.frame_hooks.append(hook)
        return theme

    def add_slider_text(self, tag, default_value, user_data, callback=None, **kwargs):
        if isinstance(user_data[-1], list):
             args = user_data[:-1]
        else:
             args = user_data

        prefix = args[0]
        singular = args[1]
        plural = args[2] if len(args) > 2 else None

        TextSlider(
            tag=tag,
            default_value=default_value,
            prefix=prefix,
            singular=singular,
            plural=plural,
            callback=callback,
            **kwargs
        )

    def hyperlink(self, text, address, icon=icons.LINK, color=(255, 138, 61)):
        with dpg.group(horizontal=True):
            dpg.add_text(icon, color=color)
            dpg.bind_item_font(dpg.last_item(), self.icon_font)

            dpg.add_button(label=text, callback=lambda: webbrowser.open(address))
            dpg.bind_item_theme(dpg.last_item(), "__hyperlinkTheme")
