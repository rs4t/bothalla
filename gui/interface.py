import dearpygui.dearpygui as dpg
from . import icons

class Interface:
    status_text = 'inactive'  # read by the main-thread status dot hook

    def get(self, tag):
        if dpg.does_item_exist(tag):
            return dpg.get_value(tag)

    def set(self, tag, value):
        if dpg.does_item_exist(tag):
            dpg.set_value(tag, value)
            user_data = dpg.get_item_user_data(tag)
            if isinstance(user_data, tuple) and len(user_data) == 3 and isinstance(user_data[0], str):
                prefix, singular, plural = user_data
                if isinstance(value, float):
                    val_text = f'{value:.2f}'
                else:
                    val_text = f'{value}'
                suffix = singular if value == 1 else plural
                dpg.configure_item(tag, format=f'{prefix}{val_text}{suffix}')

    def configure(self, tag, **kwargs):
        if dpg.does_item_exist(tag):
            dpg.configure_item(tag, **kwargs)

    def show(self, tag):
        if dpg.does_item_exist(tag):
            dpg.show_item(tag)

    def hide(self, tag):
        if dpg.does_item_exist(tag):
            dpg.hide_item(tag)

    def bind_item_theme(self, tag, theme):
        if dpg.does_item_exist(tag):
            dpg.bind_item_theme(tag, theme)

    def set_viewport_always_top(self, state: bool):
        dpg.set_viewport_always_top(state)

    def set_viewport_height(self, height):
        dpg.set_viewport_height(height)

    # specific tags i forgot why i did ts </3
    def run_button_update(self, state: bool):
        if state:
            self.configure('run_button', label=icons.SQUARE)
            self.configure('run_button_tooltip', default_value='stop')
        else:
            self.configure('run_button', label=icons.PLAY)
            self.configure('run_button_tooltip', default_value='start')

    def update_status(self, text):
        # may run on the farmer thread: only store + set label, never animate here
        self.status_text = text
        if dpg.does_item_exist('farm_status'):
            dpg.set_value('farm_status', text)
