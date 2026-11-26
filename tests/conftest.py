import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.argv[0] = str(ROOT / 'main.py')  # script_dir() -> repo root, so res/ resolves

import dearpygui.dearpygui as dpg  # noqa: E402


@pytest.fixture
def built_gui(tmp_path, monkeypatch):
    """MainGUI built in a headless dpg context; config files go to tmp_path, not data/."""
    from core.config import settings, theme, network
    for mod in (settings, theme, network):
        monkeypatch.setattr(mod, 'data_dir', lambda: tmp_path)

    from core.config import Config
    from gui.gui import MainGUI
    from gui.interface import Interface

    interface = Interface()
    gui = MainGUI(Config(), MagicMock(), interface, MagicMock(), MagicMock(), MagicMock())
    yield gui
    dpg.destroy_context()
