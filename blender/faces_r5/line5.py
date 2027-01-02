"""Where the hair of each head begins: height above the eyes (mm on a girl's head) for the angle from straight ahead, seen from the middle of the skull."""
import json, os
import numpy as np
from scipy.interpolate import PchipInterpolator
GIRL = [(0, 60), (12, 59), (24, 54.5), (34, 47), (43, 38), (51, 29), (58, 18), (64, 5), (69, -9), (74, -24), (80, -40), (100, -60)]
LOOSE = [(0, 56), (14, 56), (23, 53), (29, 47), (34, 38), (38, 27), (42, 13), (47, -5), (53, -25), (60, -48), (68, -75), (100, -80)]
BOY = [(0, 57), (16, 57.5), (30, 55.5), (42, 51), (52, 43.5), (59, 35.5), (65, 26), (71, 15.5), (77, 3), (82, -12), (86, -30), (100, -60)]
# up: the whole line higher. peak: a small point in the middle. skew: one side higher. soft: how many mm the hair needs to get dense. wide: beyond this angle the picture stays as it is. cut: up to this angle what lies below the line is taken away. wave: how much the line runs in and out
SPEC = {
 'f1': dict(up=1, soft=10, skew=1.5), 'f2': dict(up=1, peak=1.5, soft=11, wide=92), 'f4': dict(up=-1, peak=0, soft=12, wide=92, skew=1), 'f6': dict(up=0, peak=2.5, soft=12, wide=92), 'f7': dict(up=-1, soft=7, skew=-2),
 'f3': dict(up=2, soft=9, skew=1.5, wide=92), 'f5': dict(up=-1, soft=9, skew=-2, wide=92), 'f9': dict(up=0, soft=11, wide=92, skew=2, peak=1),
 'f8': dict(up=0, soft=12, wide=92, skew=-1), 'f10': dict(up=0, soft=7, skew=-2), 'f11': dict(up=-2, peak=0, soft=11, wide=92), 'f12': dict(up=0, soft=11, wide=92, skew=1.5),
 'm1': dict(up=3, soft=11, wide=92), 'm2': dict(up=-1, soft=11, wide=92, peak=2), 'm3': dict(up=1, soft=11, wide=92, skew=1), 'm4': dict(up=0, soft=11, wide=88), 'm5': dict(up=2.5, soft=11, wide=92, peak=1, skew=1), 'm6': dict(up=-1, soft=10, wide=92),
 'm7': dict(up=2, soft=12, wide=92, peak=3.5, wave=2.3, skew=1.5), 'm8': dict(up=-1, soft=10, wide=92, peak=1, wave=1.9), 'm10': dict(up=0, soft=12, wide=88, peak=1), 'm11': dict(up=1, soft=11, wide=92, skew=-2.5, wave=2.3), 'm12': dict(up=1.5, soft=10, wide=92)}


BUZZ = ('m7', 'm8', 'm11', 'm12')          # sides cut to a few millimetres: the hair line there is a fade


class Line:
    """over(p): how many millimetres a place lies inside the hair, along the skin. turn(p): the angle."""
    def __init__(me, k, eye):
        me.man = k[0] == 'm'; me.s = 1.16 if me.man else 1.; me.eye = np.asarray(eye); me.o = {**dict(up=0, peak=0, skew=0, soft=11, wide=92, wave=1.3, cut=92 if me.man else 110), **SPEC.get(k, {})}; r = np.random.default_rng(sum(map(ord, k)) * 13)
        # the sides of the boys: made/edge.json tells how far down it came in the picture, left and right, see hairline5.edge()
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'made/edge.json'); me.low = json.load(open(f)).get(k) if os.path.exists(f) and k not in BUZZ else None
        t = np.array(BOY if me.man else LOOSE if k in ('f1', 'f3', 'f5', 'f7', 'f10') else GIRL, float); me.h = PchipInterpolator(t[:, 0], t[:, 1]); g = np.arange(-110, 111, 1.)
        from scipy.ndimage import gaussian_filter1d as f; n = lambda s: (lambda z: z / z.std())(f(r.normal(size=len(g)), s)); me.g, me.n = g, me.o['wave'] * (1.5 * n(9) + 1.1 * n(3.2) + .6 * n(1.3))
    def turn(me, p):
        q = (np.atleast_2d(p) - [0, me.eye[1], me.eye[2]]) * 1000 / me.s; return np.degrees(np.arctan2(q[:, 0], q[:, 2] + 75))
    def height(me, a):
        b = np.abs(a); base = me.h(np.minimum(b, 100))
        if me.low: base = np.minimum(base, np.where(a > 0, np.interp(b, me.low[0], me.low[1]), np.interp(b, me.low[0], me.low[2])))
        return base + me.o['up'] - me.o['peak'] * np.exp(-(a / 5) ** 2) + me.o['skew'] * np.tanh(a / 20) + np.interp(a, me.g, me.n)
    def over(me, p):
        a = me.turn(p); y = (np.atleast_2d(p)[:, 1] - me.eye[1]) * 1000 / me.s; slope = (me.height(a + 1.5) - me.height(a - 1.5)) / 3 / 1.35 if me.low else me.h(np.minimum(abs(a), 99), 1) / 1.35; return (y - me.height(a)) / np.sqrt(1 + slope ** 2) * me.s
