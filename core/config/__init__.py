from .base import script_dir, data_dir, logs_dir, res_dir, get_platform  # noqa: F401
from .settings import SettingsConfig
from .network import NetworkConfig
from .theme import ThemeConfig

class Config:
    def __init__(self):
        self.version = '0.3.3'
        self.settings = SettingsConfig()
        self.network = NetworkConfig()
        self.theme = ThemeConfig()

        # resources
        self.main_font = self._font('main_file')
        self.bold_font = self._font('bold_file')
        self.icon_font = self._font('icon_file')
        self.icon = res_dir() / 'prawl-app.ico'

    def _font(self, key):
        # an old theme.cfg can name fonts that are no longer bundled (prawl's pixel fonts): use the default then
        path = res_dir() / str(self.theme.get('fonts', key))
        return path if path.is_file() else res_dir() / str(self.theme.default('fonts', key))
