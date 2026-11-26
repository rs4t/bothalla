import re
import threading
from pathlib import Path

import pytest

from core.config.settings import SettingsConfig
from ui.interface import Interface

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def settings(tmp_path):
    return SettingsConfig(tmp_path / 'settings.cfg')


@pytest.fixture
def pushed():
    return []


@pytest.fixture
def interface(settings, pushed):
    i = Interface(settings)
    i.attach(lambda event, data: pushed.append((event, data)))
    return i


def test_every_key_core_reads_is_a_setting():
    keys = {k for section in SettingsConfig.DEFAULTS.values() for k in section}
    reads = set()
    for f in (ROOT / 'core').rglob('*.py'):
        reads |= set(re.findall(r"interface\.get\('([a-z_0-9]+)'", f.read_text(encoding='utf-8')))
    assert len(reads) > 20
    assert sorted(reads - keys) == []


def test_get_returns_setting_values_and_types(interface):
    assert interface.get('match_time') == 25 and isinstance(interface.get('match_time'), int)
    assert interface.get('network_mode') is False
    assert interface.get('key_up') == 'up'
    assert interface.get('nope') is None


def test_set_then_save_round_trip(interface, settings, tmp_path):
    interface.set('match_time', 7)
    settings.save_all()
    assert SettingsConfig(tmp_path / 'settings.cfg').get('timings', 'match_time') == 7


def test_configure_totals_pushes(interface, pushed):
    interface.configure('total_gold', label=4800)
    assert pushed[-1] == ('totals', {'games': 0, 'gold': 4800, 'exp': 0})


def test_update_status_from_thread_pushes_state(settings, pushed):
    i = Interface(settings, is_running=lambda: True)
    i.attach(lambda e, d: pushed.append((e, d)))
    t = threading.Thread(target=i.update_status, args=('try disconnect (1/3)',))
    t.start(); t.join()
    assert pushed[-1] == ('status', {'text': 'try disconnect (1/3)', 'state': 'reconnecting'})


def test_push_errors_never_reach_core(settings):
    i = Interface(settings)

    def boom(e, d):
        raise RuntimeError('window gone')

    i.attach(boom)
    i.update_status('inactive')  # must not raise
    i.configure('total_exp', label=5)
    assert i.snapshot()['totals']['exp'] == 5


def test_no_window_yet_still_tracks_state(settings):
    i = Interface(settings)
    i.update_status('inactive')
    assert i.snapshot()['status'] == 'inactive'


def test_run_button_update_resolves_callables(interface, pushed):
    interface.run_button_update(lambda: False)  # core/input/sequence.py passes a lambda
    assert pushed[-1] == ('run', {'running': False})
