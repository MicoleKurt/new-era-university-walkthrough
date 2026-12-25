"""Temporary (agent traffic): one vehicle of every kind on a yard, to look at them. Not part of the campus, will be deleted."""
import math


def build(K, D):
    K.box("gate_cream", -40, 40, 0, 1.6, -22.4, -22, "xXzZY"); K.box("gate_cream", -40, 40, 0, 7, 32, 33, "xXzZY")
    for i in range(9): D.instances.setdefault(("mango_big", "narra", "mango")[i % 3], []).append([-36 + i * 9, 0, -28, i, 1.0])
    for i in range(6): D.instances.setdefault("mango", []).append([-30 + i * 12, 0, 28, i, 1.0])
    for k, x, z, a in (("pickup_bronze", -1.5, 0, 95), ("suv_silver", -1.2, 5.5, 100), ("van_white", 5.4, 4.5, 88), ("sedan_black", 9.5, 0.8, 75), ("suv_darkblue", -7.5, 6.0, 100), ("sedan_darkred", -10, 11, 60), ("mpv_silver", -12, 3, -20), ("motorcycle_ridden", 4, 9, 40),
                       ("jeepney_red", 24, 2, 25), ("jeepney_darkblue", 30, 9, 200), ("tricycle", 18, 8, 30), ("truck_white", 27, -8, 60)): D.instances.setdefault(k, []).append([x, 0, z, math.radians(a), 1.0])


import b_gate  # noqa: E402,F401  brings its surfaces
