import logging
import threading

from .status import classify_status

logger = logging.getLogger('bothalla')

TOTAL_TAGS = {'total_games': 'games', 'total_gold': 'gold', 'total_exp': 'exp'}


def settings_key_section(settings, key):
    """setting keys are unique across sections; find the one that holds key"""
    for section, options in settings.defaults.items():
        if key in options:
            return section
    return None


class Interface:
    """the bridge core talks to. same calls as the old dpg interface:
    get(<setting key>), configure(total_*, label=n), run_button_update(running), update_status(text).
    state changes are pushed to the page; pushing may happen on the farmer thread and must never raise."""

    def __init__(self, settings, is_running=lambda: False):
        self.settings = settings
        self.is_running = is_running
        self._push = None
        self._lock = threading.Lock()
        self.status = 'inactive'
        self.running = False
        self.totals = {'games': 0, 'gold': 0, 'exp': 0}

    def attach(self, push):
        self._push = push

    def push(self, event, data):
        push = self._push
        if push is None:
            return
        try:
            push(event, data)
        except Exception as e:  # window closing or not ready: the bot must keep going
            logger.debug(f'ui push dropped ({event}): {e}')

    # settings
    # ----------------------------------------------

    def get(self, key):
        section = settings_key_section(self.settings, key)
        return self.settings.get(section, key) if section else None

    def set(self, key, value):
        section = settings_key_section(self.settings, key)
        if section is None:
            raise KeyError(key)
        with self._lock:
            self.settings.set(section, key, value)
        self.push('setting', {'key': key, 'value': value})

    def all_settings(self):
        return {k: self.settings.get(s, k) for s, opts in self.settings.defaults.items() for k in opts}

    # core -> ui
    # ----------------------------------------------

    def configure(self, tag, **kwargs):
        if tag in TOTAL_TAGS and 'label' in kwargs:
            self.totals[TOTAL_TAGS[tag]] = int(kwargs['label'])
            self.push('totals', dict(self.totals))

    def update_status(self, text):
        self.status = text
        self.push('status', {'text': text, 'state': classify_status(text, bool(self.is_running()))})

    def run_button_update(self, running):
        if callable(running):  # core/input/sequence.py passes `lambda: self.farmer.running`
            running = running()
        self.running = bool(running)
        self.push('run', {'running': self.running})

    def snapshot(self):
        return {
            'settings': self.all_settings(),
            'status': self.status,
            'state': classify_status(self.status, bool(self.is_running())),
            'running': self.running,
            'totals': dict(self.totals),
        }
