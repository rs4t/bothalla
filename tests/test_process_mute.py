import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import pytest

from core.process import Process


class FakeSession:
    def __init__(self, pid):
        self.Process = SimpleNamespace(pid=pid) if pid else None
        self.SimpleAudioVolume = MagicMock()


@pytest.fixture
def env(monkeypatch):
    sessions = [FakeSession(None), FakeSession(111), FakeSession(4242)]
    pycaw = ModuleType('pycaw'); sub = ModuleType('pycaw.pycaw')
    sub.AudioUtilities = SimpleNamespace(GetAllSessions=lambda: sessions)
    pycaw.pycaw = sub
    monkeypatch.setitem(sys.modules, 'pycaw', pycaw)
    monkeypatch.setitem(sys.modules, 'pycaw.pycaw', sub)
    monkeypatch.setitem(sys.modules, 'comtypes', SimpleNamespace(CoInitialize=lambda: None))
    import core.process as cp
    monkeypatch.setattr(cp.win32gui, 'ShowWindow', lambda *a: None)
    config = SimpleNamespace(network=SimpleNamespace(get=lambda *a: 'x'))
    p = Process(config)
    monkeypatch.setattr(p, 'get_pid', lambda: 4242)
    monkeypatch.setattr(p, 'get_hwnd', lambda: 99)
    return p, sessions


def test_hide_mutes_only_the_game(env):
    p, sessions = env
    p.hide()
    sessions[2].SimpleAudioVolume.SetMute.assert_called_once_with(1, None)
    sessions[1].SimpleAudioVolume.SetMute.assert_not_called()


def test_show_unmutes_after_hide(env):
    p, sessions = env
    p.hide()
    p.show()
    assert sessions[2].SimpleAudioVolume.SetMute.call_args_list[-1].args == (0, None)


def test_show_leaves_a_mute_it_did_not_make(env):
    p, sessions = env
    p.show()  # e.g. closing bothalla while the game is visible and muted by the user
    sessions[2].SimpleAudioVolume.SetMute.assert_not_called()


def test_audio_errors_never_break_hide(env, monkeypatch):
    p, sessions = env
    sessions[2].SimpleAudioVolume.SetMute.side_effect = OSError('audio service gone')
    p.hide()  # must not raise
