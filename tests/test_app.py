from unittest.mock import MagicMock

from ui.app import session_payload, shutdown
from ui.session import SessionClock


def test_session_payload_idle():
    farmer = MagicMock(running=False, total_exp=0, total_gold=0, current_exp=0)
    p = session_payload(SessionClock(), farmer, 100.0)
    assert p == {'runtime': '0:00:00', 'rates': '– xp/h · – gold/h', 'cap': 0.0, 'cap_text': 'xp cap 0%', 'warn': False}


def test_session_payload_running_near_cap():
    clock = SessionClock()
    clock.start(0.0)
    farmer = MagicMock(running=True, total_exp=11400, total_gold=4800, current_exp=11400)
    p = session_payload(clock, farmer, 3600.0 * 4)
    assert p['runtime'] == '4:00:00'
    assert p['rates'] == '2.9k xp/h · 1.2k gold/h'
    assert p['warn'] is True and abs(p['cap'] - 11400 / 13000) < 1e-9
    assert p['cap_text'] == 'xp cap 87% · ~0:33'


def test_shutdown_saves_stops_releases_and_shows_game():
    config, farmer, keyseq, process = MagicMock(), MagicMock(running=True), MagicMock(), MagicMock()
    process.get_hwnd.return_value = 42
    shutdown(config, farmer, keyseq, process)
    config.settings.save_all.assert_called_once()
    farmer.stop.assert_called_once()
    keyseq.release_all.assert_called_once()
    process.show.assert_called_once()


def test_shutdown_without_game_window():
    config, farmer, keyseq, process = MagicMock(), MagicMock(running=False), MagicMock(), MagicMock()
    process.get_hwnd.return_value = None
    shutdown(config, farmer, keyseq, process)
    config.settings.save_all.assert_called_once()
    farmer.stop.assert_not_called()
    process.show.assert_not_called()


def test_shutdown_stops_running_farmer_even_without_game_window():
    config, farmer, keyseq, process = MagicMock(), MagicMock(running=True), MagicMock(), MagicMock()
    process.get_hwnd.return_value = None  # game crashed or was closed outside bothalla
    shutdown(config, farmer, keyseq, process)
    farmer.stop.assert_called_once()
