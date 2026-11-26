import subprocess
import threading
import time
import webbrowser
import winsound
import logging

from core._utils import calculate_exp, calculate_gold
from .interface import settings_key_section

logger = logging.getLogger('bothalla')

WIDTH = 340

# slider ranges, same as the old ui
RANGES = {
    'match_time': (1, 25),
    'early_dc_thresh': (0, 99),
    'retry_amount': (0, 10),
    'retry_delay': (1, 15),
    'queue_delay': (0, 300),
    'game_start_spam': (5, 30),
    'game_load_delay': (5, 30),
    'game_restart_delay': (0, 25),
    'disconnect_delay': (100, 1000),
    'reconnect_delay': (0, 25),
    'reconnect_amount': (1, 5),
    'keypress_hold': (0, 200),
    'keypress_delay': (50, 300),
    'beep_frequency': (100, 2000),
    'beep_duration': (10, 1000),
    'exp_multiplier': (1, 3),
    'rate_limit_wait_time': (30, 60),
    'max_games_amount': (1, 99),
}

# what "reset timings" restores to defaults (the old button aimed at these but used stale tag names)
TIMING_KEYS = ('game_start_spam', 'game_load_delay', 'game_restart_delay', 'disconnect_delay',
               'reconnect_delay', 'reconnect_amount', 'keypress_hold', 'keypress_delay')

HOTKEYS = ('key_up', 'key_down', 'key_left', 'key_right', 'key_light', 'key_heavy', 'key_throw')
LAUNCH_TIMEOUT = 120  # seconds to wait for steam to start the game


class Api:
    """methods the page calls via pywebview.api.*. dependencies are underscore attributes so they are not
    advertised to js, but pywebview can still resolve them by name: only ever load local, trusted pages.
    each call runs on its own pywebview thread, so actions that start something take _action_lock."""

    def __init__(self, config, interface, process, keyseq, farmer, update, listener, window):
        self._config = config
        self._interface = interface
        self._process = process
        self._keyseq = keyseq
        self._farmer = farmer
        self._update = update
        self._listener = listener
        self._window = window  # callable -> pywebview window or None
        self._hotkey_lock = threading.Lock()
        self._action_lock = threading.Lock()  # one start/oops/lobby action at a time; stopping is never blocked
        self._launching = threading.Event()

    def _section(self, key):
        return settings_key_section(self._config.settings, key)

    def _status(self, text):
        self._interface.update_status(text)

    def _hwnd(self):
        return self._process.get_hwnd()

    # page setup
    # ----------------------------------------------

    def state(self):
        s = self._interface.snapshot()
        s.update(ranges={k: list(v) for k, v in RANGES.items()}, version=self._config.version)
        return s

    def set_setting(self, key, value):
        section = self._section(key)
        if section is None:
            raise KeyError(key)
        default = self._config.settings.default(section, key)
        if isinstance(default, bool):
            value = bool(value)
        elif isinstance(default, int):
            value = int(round(float(value)))
            lo, hi = RANGES.get(key, (value, value))
            value = max(lo, min(hi, value))
        else:
            value = str(value)
        self._interface.set(key, value)
        if key == 'always_on_top':
            window = self._window()
            if window:
                window.on_top = value
        return value

    # main page
    # ----------------------------------------------

    def _sequence(self, mode):
        get = self._interface.get
        is_net, is_online, is_hold = get('network_mode'), get('online_mode'), get('open_menu_hold')
        dc_cmd = f"disconnect{'_net' if is_net else ''}{'_hold' if is_hold else ''}"
        rc_cmd = f"reconnect{'_net' if is_net else ''}"
        if mode == 'oops':
            return [dc_cmd, rc_cmd]
        if is_net:
            middle = ['spam_menu', 'wait_match_net'] if is_online else ['spam_menu_net']
        else:
            middle = ['spam_menu', 'wait_match']
        return ['wait_restart'] + middle + [dc_cmd, rc_cmd]

    def run(self):
        logger.info('run pressed')
        if self._farmer.running:
            self._farmer.stop()
        elif self._hwnd():
            if self._action_lock.acquire(blocking=False):
                try:
                    self._farmer.start(self._interface.get('match_time'), self._sequence('start'))
                finally:
                    self._action_lock.release()
        else:
            logger.warning('brawlhalla window not found')
            self._status('brawlhalla window not found')
        self._interface.run_button_update(self._farmer.running)
        return self._farmer.running

    def oops(self):
        logger.info('oops pressed')
        if self._hwnd() and self._farmer.running:
            if not self._action_lock.acquire(blocking=False):
                return  # a retry is already running
            try:
                self._farmer.pause()
                self._keyseq.action(self._sequence('oops'), lambda: self._farmer.running, self._farmer.network)
                self._farmer.pause()
            finally:
                self._action_lock.release()
        else:
            self._status('not running')

    def toggle_window(self):
        if not self._hwnd():
            self._status('brawlhalla window not found')
            return None
        if self._process.visible():
            self._process.hide()
            self._status('brawlhalla window hidden')
            return False
        self._process.show()
        self._status('brawlhalla window shown')
        return True

    def game_running(self):
        return bool(self._process.running())

    def launch_game(self):
        if self._process.running():
            return True
        if self._launching.is_set():
            return False  # auto launch or an earlier click is already waiting on steam
        self._launching.set()
        try:
            return self._launch()
        finally:
            self._launching.clear()

    def _launch(self):
        logger.info('starting brawlhalla via steam')
        subprocess.run('cmd /c start steam://rungameid/291550', check=False, creationflags=0x08000000)
        self._status('starting brawlhalla...')
        deadline = time.monotonic() + LAUNCH_TIMEOUT
        while not self._process.running():
            if time.monotonic() > deadline:
                self._status('brawlhalla did not start')
                return False
            time.sleep(0.5)
        self._status('brawlhalla started')
        return True

    def close_game(self):
        logger.info('terminating brawlhalla')
        if self._farmer.running:
            self._farmer.stop()
        self._process.close()
        self._status('terminated brawlhalla')
        self._interface.run_button_update(self._farmer.running)

    def estimate(self, minutes):
        mult = self._interface.get('exp_multiplier')
        return {'gold': int(calculate_gold(minutes, mult)), 'exp': int(calculate_exp(minutes, mult)), 'multiplier': mult}

    # settings
    # ----------------------------------------------

    def capture_hotkey(self, key):
        """blocks until a key is pressed; esc cancels. returns the changed bindings."""
        if key not in HOTKEYS:
            raise ValueError(key)
        with self._hotkey_lock:  # one capture at a time
            hotkey = self._listener.hotkey()
            if hotkey == 'esc':
                logger.info(f'hotkey cancelled | key: {key}')
                return {}
            changed = {}
            for other in HOTKEYS:  # key_menu is esc/enter and is never cleared
                if other != key and self._interface.get(other) == hotkey:
                    self._interface.set(other, '')
                    changed[other] = ''
            self._interface.set(key, hotkey)
            changed[key] = hotkey
            logger.info(f'hotkey saved | key: {key} | value: {hotkey}')
            return changed

    def set_menu_key(self, value):
        if value not in ('esc', 'enter'):
            raise ValueError(value)
        self._interface.set('key_menu', value)
        return value

    def beep(self):
        winsound.Beep(self._interface.get('beep_frequency'), self._interface.get('beep_duration'))

    def reset_beep(self):
        return {k: self.set_setting(k, self._config.settings.default('sound', k)) for k in ('beep_frequency', 'beep_duration')}

    def reset_timings(self):
        return {k: self.set_setting(k, self._config.settings.default(self._section(k), k)) for k in TIMING_KEYS}

    def lobby_setup(self, kind):
        steps = {
            'mini': ['lobby_setup_gamerule', 'lobby_setup_exit', 'stop_farmer'],
            'full': ['lobby_setup_gamerule', 'lobby_setup_lobby', 'lobby_setup_exit', 'lobby_setup_party', 'stop_farmer'],
        }[kind]
        if not self._hwnd():
            self._status('brawlhalla window not found')
            return False
        if not self._action_lock.acquire(blocking=False):
            return False
        try:
            self._interface.run_button_update(True)
            self._farmer.start(0, steps)
        finally:
            self._action_lock.release()
        return True

    def stop_setup(self):
        self._keyseq.release_all()
        self._farmer.stop()
        self._interface.run_button_update(self._farmer.running)

    # help
    # ----------------------------------------------

    def check_update(self):
        result = {}
        done = threading.Event()

        def callback(res):
            result['message'], result['available'] = res
            done.set()

        self._update.check(callback=callback)
        done.wait(30)
        if result.get('available') and self._update.release_url:
            result.update(url=self._update.release_url, version=self._update.latest_version)
        return result or {'message': 'update check timed out', 'available': False}

    def open_url(self, url):
        if url.startswith('https://'):
            webbrowser.open(url)

    # window
    # ----------------------------------------------

    def resize(self, height):
        window = self._window()
        if window:
            window.resize(WIDTH, int(round(height)))

    def minimize(self):
        window = self._window()
        if window:
            window.minimize()

    def close(self):
        window = self._window()
        if window:
            window.destroy()
