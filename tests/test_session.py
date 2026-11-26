from gui.session import XP_CAP, SessionClock, cap_eta_s, cap_fraction, format_hms, format_short, rates


def test_cap_matches_core():
    assert XP_CAP == 13000


def test_clock_accumulates_only_while_running():
    c = SessionClock()
    assert c.elapsed(5) == 0
    c.start(10)
    assert c.elapsed(70) == 60
    c.stop(70)
    assert c.elapsed(500) == 60
    c.start(1000)
    assert c.elapsed(1030) == 90
    c.start(1030)  # double start is harmless
    assert c.elapsed(1040) == 100


def test_rates():
    assert rates(2600, 1300, 3600) == (2600, 1300)
    assert rates(500, 100, 30) == (0, 0)


def test_cap():
    assert cap_fraction(14000) == 1
    assert cap_fraction(6500) == 0.5
    assert cap_eta_s(10400, 2600) == 3600
    assert cap_eta_s(0, 0) is None
    assert cap_eta_s(13500, 2600) == 0


def test_formatting():
    assert format_hms(8077) == '2:14:37'
    assert format_hms(0) == '0:00:00'
    assert format_short(2600) == '2.6k'
    assert format_short(950) == '950'
    assert format_short(125000) == '125k'
