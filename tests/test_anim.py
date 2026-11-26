from gui.anim import Animator, ease_out_cubic, lerp_color


def test_ease_out_cubic():
    assert ease_out_cubic(0) == 0
    assert ease_out_cubic(1) == 1
    assert ease_out_cubic(0.5) > 0.5


def test_lerp_color():
    assert lerp_color([0, 0, 0, 255], [255, 255, 255, 255], 0.5) == [128, 128, 128, 255]


def test_animator_runs_to_end_and_removes_key():
    seen = []
    a = Animator()
    a.animate('k', 0.0, 10.0, 1.0, seen.append, now=0.0)
    a.tick(0.5)
    assert 0 < seen[-1] < 10
    a.tick(1.0)
    assert seen[-1] == 10
    assert a.value('k') is None


def test_reanimate_starts_from_current_value():
    seen = []
    a = Animator()
    a.animate('k', 0.0, 10.0, 1.0, seen.append, now=0.0)
    a.tick(0.5)
    mid = seen[-1]
    a.animate('k', 0.0, 0.0, 1.0, seen.append, now=0.5)  # start arg ignored while running
    a.tick(0.5)
    assert seen[-1] == mid


def test_colors_animate():
    seen = []
    a = Animator()
    a.animate('c', [0, 0, 0, 255], [200, 100, 0, 255], 1.0, seen.append, now=0.0)
    a.tick(1.0)
    assert seen[-1] == [200, 100, 0, 255]


def test_reanimate_during_final_update_survives():
    # another thread (dpg callbacks) can re-animate a key while tick is finishing it
    a = Animator()
    seen = []

    def on_update(v):
        seen.append(v)
        if v == 10 and len(seen) == 1:
            a.animate('k', 10.0, 0.0, 1.0, seen.append, now=1.0)

    a.animate('k', 0.0, 10.0, 1.0, on_update, now=0.0)
    a.tick(1.0)
    assert a.value('k') is not None  # the new animation was not deleted
