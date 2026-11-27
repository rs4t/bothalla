from unittest.mock import MagicMock

import pytest

from core.config.settings import SettingsConfig
from core.input.sequence import KeySequence
from ui.interface import Interface


class FakeNetwork:
    """reports the match connection only after `after` checks (the game is still loading)"""

    def __init__(self, after):
        self.after, self.checks = after, 0

    def is_match_active(self):
        self.checks += 1
        return self.checks > self.after


@pytest.fixture
def seq(tmp_path):
    statuses = []
    interface = Interface(SettingsConfig(tmp_path / 'settings.cfg'))
    interface.attach(lambda e, d: statuses.append(d.get('text')) if e == 'status' else None)
    s = KeySequence(MagicMock(), interface)
    s.backend = MagicMock()
    s._sleep = lambda ms: None  # no real waiting in tests
    s.statuses = statuses
    return s


def test_connection_right_after_last_press_continues(seq):
    # 12 presses (game_start_spam default); the match connects just after the 12th, like the user's log
    seq.action(['spam_menu_net'], lambda: True, FakeNetwork(after=12))
    assert any(t and t.startswith('stabilizing connection') for t in seq.statuses)


def test_no_connection_at_all_still_stops(seq):
    seq.action(['spam_menu_net'], lambda: True, FakeNetwork(after=10**9))
    assert not any(t and t.startswith('stabilizing connection') for t in seq.statuses)
    assert seq.backend.press.call_count == 12
