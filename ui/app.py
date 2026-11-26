import json
import logging
import threading
import time
from pathlib import Path

import webview

from core.config import script_dir
from .api import WIDTH
from .session import SessionClock, cap_eta_s, cap_fraction, format_hms, format_short, rates

logger = logging.getLogger('bothalla')

WARN_AT = 0.85  # xp cap fraction where the bar turns pink


def web_dir():
    return Path(script_dir()) / 'web'


def session_payload(clock, farmer, now):
    """runtime, rates and xp cap for the page (numbers are the app's estimates)"""
    elapsed = clock.elapsed(now)
    xp_h, gold_h = rates(farmer.total_exp, farmer.total_gold, elapsed)
    frac = cap_fraction(farmer.current_exp)
    eta = cap_eta_s(farmer.current_exp, xp_h)
    cap_text = f'xp cap {int(frac * 100)}%'
    if eta and frac < 1:
        cap_text += f' · ~{format_hms(eta)[:-3]}'
    return {
        'runtime': format_hms(elapsed),
        'rates': f'{format_short(xp_h)} xp/h · {format_short(gold_h)} gold/h' if elapsed >= 60 else '– xp/h · – gold/h',
        'cap': frac,
        'cap_text': cap_text,
        'warn': frac >= WARN_AT,
    }


def shutdown(config, farmer, keyseq, process):
    """on close: save settings, stop farming, release keys, show the game window again"""
    config.settings.save_all()
    if farmer.running:  # also when the game window is already gone, or the farmer thread keeps the app alive
        logger.info('stopping farmer')
        farmer.stop()
    if process.get_hwnd():
        keyseq.release_all()
        process.show()


def run_app(config, interface, api, farmer, on_close, holder):
    """create the window and block until it closes. holder['window'] is read by the api."""
    window = webview.create_window(
        f'bothalla v{config.version}',
        url=str(web_dir() / 'index.html'),
        js_api=api,
        width=WIDTH, height=420, min_size=(WIDTH, 120),
        resizable=False, frameless=True, easy_drag=False,
        on_top=bool(interface.get('always_on_top')),
        background_color='#2a2a2d',
    )
    holder['window'] = window
    stop = threading.Event()

    def push(event, data):
        window.run_js(f'window.bh && window.bh.on({json.dumps(event)}, {json.dumps(data)})')

    def ticker():
        clock = SessionClock()
        while not stop.wait(1.0):
            now = time.monotonic()
            (clock.start if farmer.running else clock.stop)(now)
            interface.push('session', session_payload(clock, farmer, now))

    def on_loaded():
        interface.attach(push)
        interface.update_status(interface.status)  # resync anything sent before the page was ready

    def on_closing():
        stop.set()
        interface.attach(None)  # the bot may still report status while shutting down
        on_close()

    window.events.loaded += on_loaded
    window.events.closing += on_closing
    threading.Thread(target=ticker, daemon=True, name='session-ticker').start()
    webview.start(gui='edgechromium', debug=False)
