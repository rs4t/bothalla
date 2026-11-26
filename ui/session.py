# session stats helpers. numbers come from the app's xp/gold estimates, so rates are approximate

XP_CAP = 13000  # same limit core/farmer.py waits on when rate limit detect is on


class SessionClock:
    """runtime that only counts while farming"""

    def __init__(self):
        self._total = 0.0
        self._since = None

    def start(self, now):
        if self._since is None:
            self._since = now

    def stop(self, now):
        if self._since is not None:
            self._total += now - self._since
            self._since = None

    def elapsed(self, now):
        return self._total + (now - self._since if self._since is not None else 0.0)


def rates(total_exp, total_gold, elapsed_s):
    """per hour; 0 for the first minute so the numbers don't spike"""
    if elapsed_s < 60:
        return 0, 0
    per_h = 3600 / elapsed_s
    return total_exp * per_h, total_gold * per_h


def cap_fraction(current_exp):
    return max(0.0, min(1.0, current_exp / XP_CAP))


def cap_eta_s(current_exp, xp_per_hour):
    if xp_per_hour <= 0:
        return None
    return max(0, XP_CAP - current_exp) / xp_per_hour * 3600


def format_hms(seconds):
    s = int(seconds)
    return f'{s // 3600}:{s % 3600 // 60:02}:{s % 60:02}'


def format_short(n):
    if n < 1000:
        return f'{int(n)}'
    k = n / 1000
    return f'{k:.1f}k' if k < 100 else f'{int(k)}k'
