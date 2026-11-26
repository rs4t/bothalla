from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from core.config.settings import SettingsConfig
from ui.api import Api, RANGES, TIMING_KEYS
from ui.interface import Interface


@pytest.fixture
def env(tmp_path):
    settings = SettingsConfig(tmp_path / 'settings.cfg')
    pushed = []
    interface = Interface(settings)
    interface.attach(lambda e, d: pushed.append((e, d)))
    window = SimpleNamespace(on_top=True, resized=None)
    window.resize = lambda w, h: setattr(window, 'resized', (w, h))
    farmer = MagicMock(running=False, total_exp=0, total_gold=0, current_exp=0)
    process = MagicMock()
    process.get_hwnd.return_value = None
    listener = MagicMock()
    api = Api(SimpleNamespace(settings=settings, version='0.4.0'), interface, process, MagicMock(), farmer, MagicMock(), listener, lambda: window)
    return SimpleNamespace(api=api, interface=interface, pushed=pushed, window=window, farmer=farmer, process=process, listener=listener)


def test_public_surface_hides_internals(env):
    public = {n for n in vars(env.api) if not n.startswith('_')}
    assert public == set()  # pywebview exposes public attributes to js


def test_set_setting_casts_and_clamps(env):
    assert env.api.set_setting('match_time', '7.0') == 7
    assert env.interface.get('match_time') == 7
    assert env.api.set_setting('match_time', 99) == RANGES['match_time'][1]
    assert env.api.set_setting('network_mode', 1) is True


def test_set_setting_unknown_key(env):
    with pytest.raises(KeyError):
        env.api.set_setting('nope', 1)


def test_always_on_top_applies_to_window(env):
    env.api.set_setting('always_on_top', False)
    assert env.window.on_top is False


def test_run_without_game_reports_and_does_not_start(env):
    env.api.run()
    assert ('status', {'text': 'brawlhalla window not found', 'state': 'error'}) in env.pushed
    env.farmer.start.assert_not_called()


def test_run_with_game_starts_default_sequence(env):
    env.process.get_hwnd.return_value = 123
    env.api.run()
    env.farmer.start.assert_called_once_with(25, ['wait_restart', 'spam_menu', 'wait_match', 'disconnect', 'reconnect'])


def test_run_while_running_stops(env):
    env.farmer.running = True
    env.api.run()
    env.farmer.stop.assert_called_once()


def test_capture_hotkey_clears_conflicts(env):
    env.listener.hotkey.return_value = 'left'
    result = env.api.capture_hotkey('key_up')
    assert env.interface.get('key_up') == 'left'
    assert env.interface.get('key_left') == ''
    assert result == {'key_up': 'left', 'key_left': ''}


def test_capture_hotkey_esc_cancels(env):
    env.listener.hotkey.return_value = 'esc'
    assert env.api.capture_hotkey('key_up') == {}
    assert env.interface.get('key_up') == 'up'


def test_capture_hotkey_never_clears_menu_key(env):
    env.api.set_menu_key('enter')
    env.listener.hotkey.return_value = 'enter'
    env.api.capture_hotkey('key_light')
    assert env.interface.get('key_menu') == 'enter'


def test_reset_timings(env):
    for k in TIMING_KEYS:
        env.api.set_setting(k, RANGES[k][1])
    values = env.api.reset_timings()
    for k in TIMING_KEYS:
        assert env.interface.get(k) == SettingsConfig.DEFAULTS[env.api._section(k)][k] == values[k]


def test_menu_key(env):
    env.api.set_menu_key('enter')
    assert env.interface.get('key_menu') == 'enter'
    with pytest.raises(ValueError):
        env.api.set_menu_key('space')


def test_state_has_everything_the_page_needs(env):
    s = env.api.state()
    assert {'settings', 'status', 'state', 'running', 'totals', 'ranges', 'version'} <= set(s)
    assert s['settings']['match_time'] == 25


def test_resize_keeps_width(env):
    env.api.resize(412.6)
    assert env.window.resized == (340, 413)


def _block_first_call(mock_method):
    import threading
    entered, release = threading.Event(), threading.Event()

    def slow(*a, **k):
        entered.set()
        release.wait(5)

    mock_method.side_effect = slow
    return entered, release


def test_double_oops_runs_one_sequence(env):
    import threading
    env.process.get_hwnd.return_value = 1
    env.farmer.running = True
    keyseq = env.api._keyseq
    entered, release = _block_first_call(keyseq.action)
    t = threading.Thread(target=env.api.oops)
    t.start(); entered.wait(5)
    env.api.oops()  # second click while the first sequence runs: ignored
    release.set(); t.join(5)
    assert keyseq.action.call_count == 1


def test_stop_works_while_oops_runs(env):
    import threading
    env.process.get_hwnd.return_value = 1
    env.farmer.running = True
    entered, release = _block_first_call(env.api._keyseq.action)
    t = threading.Thread(target=env.api.oops)
    t.start(); entered.wait(5)
    env.api.run()  # stop must never be blocked
    release.set(); t.join(5)
    env.farmer.stop.assert_called_once()


def test_second_launch_while_launching_is_ignored(env, monkeypatch):
    import threading
    import ui.api as api_mod
    calls = []
    monkeypatch.setattr(api_mod.subprocess, 'run', lambda *a, **k: calls.append(a))
    started = threading.Event()
    state = {'n': 0}

    def running():
        state['n'] += 1
        started.set()
        return state['n'] > 3

    env.process.running.side_effect = running
    monkeypatch.setattr(api_mod.time, 'sleep', lambda s: None)
    t = threading.Thread(target=env.api.launch_game)
    env.api._launching.set()  # simulate a launch in progress
    assert env.api.launch_game() is False
    env.api._launching.clear()
    t.start(); t.join(5)
    assert len(calls) == 1
