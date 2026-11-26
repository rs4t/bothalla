import time

import dearpygui.dearpygui as dpg

from gui.anim import Animator
from gui.widgets.toggle import ToggleSwitch


def test_toggle_knob_slides_and_value_flips():
    dpg.create_context()
    try:
        anim = Animator()
        with dpg.window():
            ts = ToggleSwitch(label='x', tag='t_test', width=200, height=20, animator=anim)
        x0 = dpg.get_item_configuration(ts.knob_id)['pmin'][0]
        ts._on_click(None, None)
        assert dpg.get_value('t_test') is True
        assert anim.value(f'toggle-{ts.drawlist_id}-x') is not None  # animating, not jumped
        anim.tick(time.perf_counter() + 1)
        x1 = dpg.get_item_configuration(ts.knob_id)['pmin'][0]
        assert x0 == ts.x_pos_off and abs(x1 - ts.x_pos_on) < 1e-6
    finally:
        dpg.destroy_context()
