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
