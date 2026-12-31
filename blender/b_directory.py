"""Directory boards: green metal, white letters, at the entrance halls and stair landings of the Main Building, the School of Management and the Professional Schools.

The boards name only what neu.edu.ph lists with its floor (pages read on 25 December 2026: contact, academics, admissions, student services). Left out because the pages
contradict each other: Engineering and Architecture (M123, M124), Communication (M128, M328), NSTP (M201, which the enrolment steps give to the cashier), Graduate Studies (B410,
B449), Accountancy (S301, S414), International Relations (S401, S503), Medicine, Nursing, Midwifery, Respiratory Therapy and Medical Technology.
That such boards hang at these places is an ESTIMATE; no photograph shows one. The order of the rooms along the corridors is not known, so no board points a way.

build(K) runs after the buildings it belongs to: it looks for the wall behind each place in the finished parts, so the boards follow when a wall is moved. A place without a flat wall gets none.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import look
from kit import Face
from parts import picture

FONT = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
look.define("dir_frame", "metal", "#b9bdba", dirt=0.15)
W, H, LOW = 0.90, 1.20, 1.10                            # size and lower edge above the floor

MAIN = {1: [("M106", "Admission Office")],
        2: [("M201 - M202", "Cashier"), ("M210", "Guidance and Counseling Center"), ("M217", "Admission, Scholarship, Financial Assistance and Marketing Office"), ("M235", "College Clinic")],
        3: [("M303", "Alternative Learning System"), ("M325", "College of Arts and Sciences")],
        4: [("", "University Hall"), ("M410", "Office of Student Discipline"), ("M415", "College of Informatics and Computing Studies"), ("M418", "College of Criminology"), ("M434", "Office of Student Affairs and Services"), ("M434", "Central Student Council")]}
SOM = {1: [("S101", "College of Business Administration")], 5: [("", "ETEEAP Office")]}
PSB = {2: [("P211", "College of Law"), ("P215", "College of Physical Therapy")]}
NTH = {1: "1ST FLOOR", 2: "2ND FLOOR", 3: "3RD FLOOR", 4: "4TH FLOOR", 5: "5TH FLOOR"}
BOARDS = dict(main=("MAIN BUILDING", MAIN), **{f"main{i}": ("MAIN BUILDING", {i: MAIN[i]}) for i in MAIN}, som=("SCHOOL OF MANAGEMENT", SOM), som5=("SCHOOL OF MANAGEMENT", {5: SOM[5]}), psb=("PROFESSIONAL SCHOOLS BUILDING", PSB))
UVS = {}


def wrapped(d, s, f, w):
    out = [""]
    for q in s.split():
        t = (out[-1] + " " + q).strip()
        if d.textlength(t, font=f) <= w: out[-1] = t
        else: out.append(q)
    return out


def board(title, floors, w=1024):
    """One board: the building in a band above, below it the floors with their rooms. Letters are as large as the list allows."""
    h = round(w * H / W); im = Image.new("RGB", (w, h), "#1c5a3d"); d = ImageDraw.Draw(im); font = lambda n: ImageFont.truetype(FONT, int(n)); white = "#f4f5f0"; m = 56; d.rectangle([0, 0, w, 176], fill="#143f2b"); d.rectangle([0, 176, w, 184], fill="#e3c65a")
    n = 84
    while d.textlength(title, font=font(n)) > w - 2 * m: n -= 1
    d.text((w / 2, 66), title, white, font=font(n), anchor="mm"); d.text((w / 2, 134), "NEW ERA UNIVERSITY", "#e3c65a", font=font(38), anchor="mm")
    for size in range(78 if len(floors) == 1 else 60, 24, -1):
        f, g = font(size), font(size * 1.12); rows = []; y = 184 + size * 0.8
        for k in sorted(floors):
            rows.append((m, y, NTH[k], g, "#e3c65a")); y += size * 1.62; rows.append((m, y - size * 0.26, None, None, None)); wide = max(d.textlength(a, font=f) for a, _ in floors[k]); above = wide > w * 0.28; x = m if above or not wide else m + wide + size * 0.6
            for a, b in floors[k]:
                if a: rows.append((m, y, a, f, white)); y += size * 1.12 if above and wide else 0
                for t in wrapped(d, b, f, w - m - x): rows.append((x, y, t, f, white)); y += size * 1.12
                y += size * 0.30
            y += size * 0.55
        if y < h - 20: break
    for x, y, t, f, c in rows: d.rectangle([m, y, w - m, y + 4], fill="#7fa38f") if t is None else d.text((x, y), t, c, font=f)
    return im


def pictures():
    """Four boards share a square sheet, because the page keeps pictures no larger than that."""
    if "dir_sheet0" in look.SPEC: return
    for s in range(0, len(BOARDS), 4):
        im = Image.new("RGB", (1024, 1024), "#1c5a3d")
        for i, k in enumerate(list(BOARDS)[s : s + 4]): x, y = 512 * (i % 2), 512 * (i // 2); im.paste(board(*BOARDS[k]).resize((508, 508), Image.LANCZOS), (x + 2, y + 2)); u0, u1, v0, v1 = (x + 3) / 1024, (x + 509) / 1024, 1 - (y + 509) / 1024, 1 - (y + 3) / 1024; UVS[k] = (f"dir_sheet{s // 4}", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        look.define(f"dir_sheet{s // 4}", "image", image=picture(f"dir_sheet{s // 4}", im), roughness=0.45)


# ------------------------------------------------------------------ walls
def near(K, groups, at, r=3.2):
    """Triangles of some groups around a point."""
    lo, hi = np.array(at) - r, np.array(at) + r; T = []
    for (g, _), (V, F, U, S) in K.parts.items():
        if not g.startswith(groups) or not len(F): continue
        P = np.array(V); n = np.array([len(f) for f in F]); at = np.concatenate([[0], np.cumsum(n)[:-1]]); q = P[np.fromiter((i for f in F for i in f), np.int64, n.sum())]
        for k in np.nonzero((np.minimum.reduceat(q, at) < hi).all(1) & (np.maximum.reduceat(q, at) > lo).all(1))[0]: f = q[at[k] : at[k] + n[k]]; T += [f[[0, i, i + 1]] for i in range(1, len(f) - 1)]
    return np.array(T) if T else np.zeros((0, 3, 3))


def hit(T, o, d):
    """Distance to the first triangle along a ray, or None."""
    if not len(T): return None
    o, d = np.array(o, float), np.array(d, float); a, e, f = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; p = np.cross(d, f); q = (e * p).sum(1); ok = np.abs(q) > 1e-9; k = 1 / np.where(ok, q, 1); s = o - a; u = (s * p).sum(1) * k; r = np.cross(s, e); v = (r @ d) * k; t = (f * r).sum(1) * k
    t = t[ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-4)]; return float(t.min()) if len(t) else None


def hang(K, group, groups, key, x, y, z, n, reach=2.6):
    """Board for a reader who stands at (x, y, z), y the floor, and looks against n, the direction from the wall into the room."""
    n = np.array([n[0], 0.0, n[1]]) / math.hypot(*n); u = np.array([n[2], 0.0, -n[0]]); T = near(K, groups, (x, y + 1.2, z)); down = hit(T, (x, y + 1.0, z), (0, -1, 0)); y = y + 1.0 - down if down else y; c = np.array([x, y, z])
    far = [hit(T, c + u * a + np.array([0, v, 0]), -n) for a in np.linspace(-W / 2 - 0.03, W / 2 + 0.03, 8) for v in np.linspace(LOW - 0.03, LOW + H + 0.03, 9)]
    if None in far or max(far) - min(far) > 0.02 or min(far) > reach: print("no flat wall for the directory", key, [round(x, 2), round(y, 2), round(z, 2)], [None if None in far else (round(min(far), 2), round(max(far), 2))]); return None
    p = c - n * min(far); was, K.group = K.group, group; name, uv = UVS[key]; a, b, v0, v1, e = -W / 2, W / 2, y + LOW, y + LOW + H, 0.022; at = lambda s, v, d: tuple(p + u * s + n * d + np.array([0, v - p[1], 0]))
    K.poly(name, [at(a, v0, 0.018), at(b, v0, 0.018), at(b, v1, 0.018), at(a, v1, 0.018)], tuple(n), uv)
    for s0, s1, w0, w1, N in ((a - e, a, v0 - e, v1 + e, u * -1), (b, b + e, v0 - e, v1 + e, u), (a, b, v0 - e, v0, (0, -1, 0)), (a, b, v1, v1 + e, (0, 1, 0))):          # frame
        K.poly("dir_frame", [at(s0, w0, 0.030), at(s1, w0, 0.030), at(s1, w1, 0.030), at(s0, w1, 0.030)], tuple(n)); s = s0 if N[1] == 0 and N @ u < 0 else s1 if N[1] == 0 else None
        K.poly("dir_frame", [at(s, w0, 0), at(s, w1, 0), at(s, w1, 0.03), at(s, w0, 0.03)] if s is not None else [at(s0, w0 if N[1] < 0 else w1, 0), at(s1, w0 if N[1] < 0 else w1, 0), at(s1, w0 if N[1] < 0 else w1, 0.03), at(s0, w0 if N[1] < 0 else w1, 0.03)], tuple(N))
    K.group = was; return [round(float(q), 2) for q in p]


def places():
    """(group of the parts, groups of the wall, board, x, floor, z, direction from the wall into the room) in campus metres on the flat model."""
    import b_main as M
    cross = (M.N_FRONT - 7.60) / 2; out = [("entrance_in_d", ("main",), "main", 1.66, M.FL[0], cross, (0, 1))]          # straight ahead of whoever comes through the entrance hall, beside the glazed cabinet
    for i, y in enumerate(M.FL): out += [("main_d", ("main",), f"main{i + 1}", s * (M.TI + 0.95), y, cross, (0, 1)) for s in (-1, 1)]          # where the stairs meet the corridor behind the lobby
    import b_management, b_management_in as I, site_plan as P
    B = b_management; base = P.ground((B.X0 + B.X1) / 2, (B.Z0 + B.Z1) / 2)
    if b_management.OPEN: out += [("management_in_d", ("management",), "som", -166.0, base + I.F1, I.HZ, (0, 1)), ("management_in_d", ("management",), "som5", I.EYE + 10.45, base + I.F5, I.HZ, (0, -1))]          # opposite the entrance; opposite the lifts
    import b_professional as Q
    from parts import turned
    c = P.BUILDINGS["professional"]; t = turned(-269.5, -164.0, c["heading"]); x, y, z = t(-10.0, P.ground(-269.5, -164.0) + 0.14 + 0.36, Q.ZF - 1.2); a = t(0, 0, 0); b = t(0, 0, -1); out.append(("professional_d", ("professional",), "psb", x, y, z, (b[0] - a[0], b[2] - a[2])))          # under the end of the porch, on the blue wall above the ramp
    return out


def build(K, D=None):
    """All boards whose building is there. Returns where they hang: board, middle of its foot line on the wall."""
    pictures(); have = {g.split("_")[0] for g, _ in K.parts}; out = []
    for group, groups, key, x, y, z, n in places():
        if groups[-1] in have:
            p = hang(K, group, groups, key, x, y, z, n)
            if p: out.append((key, p, n))
    return out
