import threading
import time

# tiny tween engine, ticked once per frame from main.py.
# animate() is also called from dpg's callback thread (button/toggle callbacks), hence the lock.


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(a, b, t):
    return [round(lerp(x, y, t)) for x, y in zip(a, b)]


class Animator:
    def __init__(self):
        self._anims = {}  # key -> [start, end, t0, duration, on_update, current]
        self._lock = threading.Lock()

    def animate(self, key, start, end, duration, on_update, now=None):
        now = time.perf_counter() if now is None else now
        with self._lock:
            running = self._anims.get(key)
            if running:
                start = running[5]  # continue smoothly from where it is
            self._anims[key] = [start, end, now, duration, on_update, start]

    def value(self, key):
        anim = self._anims.get(key)
        return anim[5] if anim else None

    def tick(self, now):
        with self._lock:
            items = list(self._anims.items())
        for key, anim in items:
            start, end, t0, duration, on_update, _ = anim
            t = 1.0 if duration <= 0 else min(1.0, (now - t0) / duration)
            e = ease_out_cubic(t)
            cur = lerp_color(start, end, e) if isinstance(start, (list, tuple)) else lerp(start, end, e)
            anim[5] = cur
            on_update(cur)
            if t >= 1.0:
                with self._lock:
                    if self._anims.get(key) is anim:  # not replaced by a new animate() meanwhile
                        del self._anims[key]
