import re
from pathlib import Path

import dearpygui.dearpygui as dpg

ROOT = Path(__file__).resolve().parent.parent


def test_every_tag_core_reads_exists(built_gui):
    tags = set()
    for f in (ROOT / 'core').rglob('*.py'):
        tags |= set(re.findall(r"interface\.(?:get|configure|set)\('([a-z_0-9]+)'", f.read_text(encoding='utf-8')))
    assert len(tags) > 20  # sanity: the regex actually found core's reads
    missing = sorted(t for t in tags if not dpg.does_item_exist(t))
    assert missing == []


def test_settings_round_trip(built_gui):
    from core.config.settings import SettingsConfig
    dpg.set_value('match_time', 7)
    dpg.set_value('network_mode', not dpg.get_value('network_mode'))
    want_net = dpg.get_value('network_mode')
    built_gui.config.settings.save_all()
    fresh = SettingsConfig()
    assert int(fresh.get('timings', 'match_time')) == 7
    assert bool(fresh.get('network', 'network_mode')) == want_net


def test_fit_request_made_during_measure_is_kept(built_gui, monkeypatch):
    import gui.gui as gg
    built_gui.fit_height('main_group')

    def rect_size(tag):
        built_gui.fit_height('settings_group')  # a nav click landing mid-measure
        return [100, 100]

    monkeypatch.setattr(gg.dpg, 'get_item_rect_size', rect_size)
    monkeypatch.setattr(gg.dpg, 'get_viewport_height', lambda: 0)
    monkeypatch.setattr(gg.dpg, 'get_viewport_client_height', lambda: 0)
    monkeypatch.setattr(built_gui.interface, 'set_viewport_height', lambda h: None)
    built_gui._fit_hook(0)
    built_gui._fit_hook(0)
    assert built_gui._fit is not None and built_gui._fit['page'] == 'settings_group'
