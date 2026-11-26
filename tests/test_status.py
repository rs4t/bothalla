import threading
from unittest.mock import MagicMock

import pytest

from gui.status import STATE_COLORS, classify_status


@pytest.mark.parametrize('text,running,state', [
    ('inactive', False, 'idle'),
    ('brawlhalla window hidden', False, 'idle'),
    ('terminated brawlhalla', False, 'idle'),
    ('failed! set keybinds!', False, 'error'),
    ('brawlhalla window not found', False, 'error'),
    ('active (12:30)', True, 'running'),
    ('match detected, resuming...', True, 'running'),
    ('spamming through menu!', True, 'running'),
    ('try disconnect (1/3)', True, 'reconnecting'),
    ('early disconnect detected', True, 'reconnecting'),
    ('exp rate limit reset in 45:00', True, 'cooldown'),
    ('paused', True, 'cooldown'),
    ('stopping...', True, 'stopping'),
    ('max games reached...', True, 'stopping'),
    ('something new', True, 'running'),
])
def test_classify(text, running, state):
    assert classify_status(text, running) == state


def test_every_state_has_a_color():
    for state in ('idle', 'running', 'reconnecting', 'cooldown', 'stopping', 'error'):
        assert len(STATE_COLORS[state]) == 4


def test_update_status_from_thread_does_not_touch_animator(monkeypatch):
    import gui.interface as gi
    monkeypatch.setattr(gi.dpg, 'configure_item', lambda *a, **k: None)
    monkeypatch.setattr(gi.dpg, 'does_item_exist', lambda *a, **k: False)  # no dpg context in this test
    interface = gi.Interface()
    interface.animator = MagicMock()
    t = threading.Thread(target=interface.update_status, args=('try disconnect (1/3)',))
    t.start(); t.join()
    assert interface.status_text == 'try disconnect (1/3)'
    interface.animator.animate.assert_not_called()
