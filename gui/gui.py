import dearpygui.dearpygui as dpg
from .themes import create_themes, create_fonts
from .views import MainView, SettingsView, HelpView
from .views.main import MainCallbacks
from .views.settings import SettingsCallbacks
from .views.help import HelpCallbacks
from core.input import KeyListener
from .anim import Animator

MAIN_SIZE = (340, 218)  # starting size; height then follows the page content
WINDOW_PAD = 12  # matches mvStyleVar_WindowPadding in themes.py

class MainGUI:
    def __init__(self, config, process, interface, keyseq, farmer, update):
        self.config = config
        self.process = process
        self.interface = interface
        self.keyseq = keyseq
        self.farmer = farmer
        self.update = update
        self.listener = KeyListener()
        self.animator = Animator()
        self.frame_hooks = []  # callables(now), run every frame on the main thread
        self._fit = None

        dpg.create_context()
        create_themes(config)
        self.main_font, self.icon_font, self.bold_font, self.big_font = create_fonts(config)

        # create view callbacks
        self.main_callbacks = MainCallbacks(self)
        self.settings_callbacks = SettingsCallbacks(self)
        self.help_callbacks = HelpCallbacks(self)

        # attach nav callbacks so views can call self.callbacks.show_something_group
        for cb in (self.main_callbacks, self.settings_callbacks, self.help_callbacks):
            setattr(cb, 'show_main_group', self._show_main_group)
            setattr(cb, 'show_settings_group', self._show_settings_group)
            setattr(cb, 'show_help_group', self._show_help_group)

        self.farmer.set_on_stop_callback(self.main_callbacks.on_timer_stopped)

        # setup pages
        fonts = (self.main_font, self.icon_font, self.bold_font, self.big_font)
        self.main_view = MainView(config, interface, self.main_callbacks, fonts, gui=self)
        self.settings_view = SettingsView(config, interface, self.settings_callbacks, fonts, gui=self)
        self.help_view = HelpView(config, interface, self.help_callbacks, fonts, gui=self)

        self.last_settings_tab_group = 'settings_loop_group'

        self._create_widgets()
        self.fit_height('main_group')

    def tick(self, now):
        self.animator.tick(now)
        for hook in self.frame_hooks:
            hook(now)

    def _create_widgets(self):
        with dpg.window(tag='main'):
            dpg.bind_item_theme(dpg.last_item(), '__windowTheme')
            dpg.bind_font(self.main_font)
            self.main_view.build()
            self.settings_view.build()
            self.help_view.build()
        self._page_alpha = {}
        for page in self.PAGES:
            with dpg.theme() as theme:
                with dpg.theme_component(dpg.mvAll):
                    self._page_alpha[page] = dpg.add_theme_style(dpg.mvStyleVar_Alpha, 1.0, category=dpg.mvThemeCat_Core)
            dpg.bind_item_theme(page, theme)
        self.frame_hooks.append(self._fit_hook)

    # nav callbacks
    # ----------------------------------------------

    PAGES = ('main_group', 'settings_group', 'help_group')

    def _show_page(self, page):
        for tag in self.PAGES:
            (self.interface.show if tag == page else self.interface.hide)(tag)
        # fade the new page in from transparent
        alpha = self._page_alpha[page]
        dpg.set_value(alpha, [0.0])
        self.animator.animate(f'page-{page}', 0.0, 1.0, 0.18, lambda v: dpg.set_value(alpha, [v]))
        self.fit_height(page)

    def _show_main_group(self, sender=None, app_data=None, user_data=None):
        self._show_page('main_group')

    def _show_settings_group(self, sender=None, app_data=None, user_data=None):
        self._show_page('settings_group')

    def _show_help_group(self, sender=None, app_data=None, user_data=None):
        self._show_page('help_group')

    # window height follows the shown page's real size (measured after it renders)
    # ----------------------------------------------

    def fit_height(self, page):
        self._fit = {'page': page, 'frames': 2}

    def _fit_hook(self, now):
        fit = self._fit  # nav callbacks run on dpg's callback thread and may replace it meanwhile
        if not fit:
            return
        fit['frames'] -= 1
        if fit['frames'] > 0:
            return
        content = dpg.get_item_rect_size(fit['page'])[1]
        frame = dpg.get_viewport_height() - dpg.get_viewport_client_height()  # title bar + borders
        if self._fit is fit:
            self._fit = None
        if content > 0:
            self.interface.set_viewport_height(int(content + 2 * WINDOW_PAD + frame))
