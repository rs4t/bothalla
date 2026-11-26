from .base import script_dir, data_dir, logs_dir, res_dir, get_platform  # noqa: F401
from .settings import SettingsConfig
from .network import NetworkConfig

class Config:
    def __init__(self):
        self.version = '0.4.0'
        self.settings = SettingsConfig()
        self.network = NetworkConfig()
