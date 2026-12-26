"""What visitors meet on the campus: tour stops and their texts, walking students, doors to other floors, and the campus map.

Positions are x, z in the campus frame with heights above the finished ground, so they follow kerbs and slopes.
"""
import json
import math
import os
from itertools import cycle

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import b_ground
import site_plan as P
import terrain

BOUNDS = (-346.0, -262.0, 178.0, 212.0)          # part of the campus that has a ground light map, x0 z0 x1 z1
MAP = (-346.0, -240.0, 172.0, 206.0)
NEU = "https://neu.edu.ph/main/about-us"
FB = "https://www.facebook.com/Neu.ph.official/posts/"


def floor(x, z):
    return float(b_ground.level(x, z)) + terrain.lift(x, z)


def at(x, h, z):
    """A point `h` metres above the ground."""
    return [round(x, 2), round(floor(x, z) + h, 2), round(z, 2)]


def on(x, y, z):
    """A point at a building's own height."""
    return [round(x, 2), round(y + float(terrain.building(x, z)[0]), 2), round(z, 2)]


def stop(id, title, subtitle, body, position, radius, camera, target, source):
    return dict(id=id, title=title, subtitle=subtitle, body=body, position=position, radius=radius, camera=dict(position=camera, target=target), sourced=bool(source), source=source or None)


def stops():
    return [
        stop("gate", "Main gate", "Central Avenue", "Cars pass under the white canopy and people walk through the hall beside it. Behind the gate a covered walk leads all the way to the Main Building, so nobody has to cross the campus in the rain.",
             at(4.5, 0, 176), 12, at(9.0, 1.65, 187.0), at(-3.0, 3.6, 170.5), NEU),
        stop("rotunda", "Rotunda", "Arrival", "Every car turns around this planted island below the main entrance. Red planters and twin stairs lead up to the road in front of the Main Building.",
             at(-10.5, 0, 48), 9, at(6.3, 1.65, 57.4), at(-1.6, 6.2, 28.0), NEU),
        stop("main", "Main Building", "Inaugurated May 10, 1986", "The permanent campus opened here in 1986, when the school was still New Era College. The front between the red towers holds the entrance, and two long wings run left and right of it to the end pavilions.",
             at(0, 0, 13.4), 9, at(-17, 1.75, 19.6), at(1, 8.0, 0), NEU),
        stop("courtyard", "Inner courtyard", "Main Building", "Behind the front wing, open galleries on four floors look onto three courts. The largest court follows pictures of the NEU Fair of 2026; the two smaller ones are an estimate.",
             on(-38, -1.25, -26), 11, on(-15, 0.5, -29.0), on(-45, 5.0, -18), None),
        stop("gym", "NEU Gymnasium", "Main Building, 4th floor", "The university reopened its renovated gymnasium in 2023. The full-size basketball court lies on the 4th floor of the Main Building's west end, under the black steel trusses of the hipped roof.",
             on(-72.8, 9.45, -21.6), 9, on(-83.1, 13.9, -27.8), on(-70.0, 10.4, -18.2), FB + "one-day-after-the-neu-hunters-won-the-psl-21u-championship-two-milestone-events/368711622168033/"),
        stop("covered-court", "NEU Covered Court", "Behind the Main Building", "An arched roof on steel trusses keeps this open court usable in every season. Classes, assemblies and sports events share it.",
             at(-80, 0, -61), 12, at(-97, 1.75, -53), at(-72, 3.2, -64), FB + "one-day-after-the-neu-hunters-won-the-psl-21u-championship-two-milestone-events/368711622168033/"),
        stop("school", "Integrated School", "Buildings A and B", "Elementary and high school moved into their own buildings on the campus in 1991. The two long blocks face each other across a lawn.",
             at(-190, 0, -48.0), 11, at(-209, 1.65, -47.8), at(-160, 5.6, -48.2), NEU),
        stop("field", "Open field", "North of the Integrated School", "The largest open space of the campus. Its stage serves field demonstrations and school programmes.",
             at(-172, 0, -124), 14, at(-140, 1.75, -146), at(-200, 5.0, -112), NEU),
        stop("professional", "Professional Schools Building", "Inaugurated June 17, 2014", "Law, medicine and other professional programmes are taught here. Blue end blocks and white bands make it easy to spot across the field.",
             at(-242, 0, -209), 11, at(-241.5, 1.65, -216.5), at(-257, 8.6, -188), NEU),
        stop("recreation", "Central Recreation and Fitness Center", "Opened October 2019", "This sports hall stands just west of the Lokal. New Era University reported on its opening in October 2019.",
             at(-255, 0, 54), 9, at(-246.4, 1.65, 57.4), at(-268, 7.6, 49), FB + "2169202656512631/"),
        stop("lokal", "Lokal ng New Era University", "Iglesia ni Cristo", "The house of worship of the New Era University congregation. Slender spires rise over the gable and the side piers of its front.",
             at(-185.2, 0, 79.5), 9, at(-189.0, 1.65, 83.5), at(-184.5, 5.4, 66.0), "https://directory.iglesianicristo.net/locales/new-era-university"),
        stop("management", "School of Management", "Inaugurated August 2019", "Home of Business Administration, Accountancy and International Relations. The five floors end in a teal roof with bright green eaves. The glass doors under the canopy lead into the lobby.",
             at(-163, 0, 156.5), 11, at(-162.6, 1.65, 175.8), at(-167, 8.4, 149), NEU),
        *management_inside(),
        stop("unlad", "UNLAD Trade Center", "Central Avenue", "Shops and food stalls stand round a tented yard on Central Avenue. UNLAD opened the centre in August 2023. A passage leads to the food hall behind the shops.",
             at(-122.5, 0, 173), 11, at(-127.0, 1.65, 187.9), at(-114.5, 2.8, 172.3), "https://www.facebook.com/UNLADInc/posts/a-new-chapter-delegates-have-witnessed-the-grand-opening-of-the-unlad-trade-cent/700710992101595/"),
        *utc_inside(),
        *library_inside(),
        *recreation_inside(),
        stop("library", "NEU Library", "University library since 2024", "The building housed the Iglesia ni Cristo Library until it was turned over to New Era University in 2024.",
             at(79, 0, 47), 10, at(71.8, 1.75, 50), at(84, 7.5, 51), FB + "fact-45-in-2024-the-building-that-once-housed-the-iglesia-ni-cristo-library-was/747001731005685/"),
        stop("barn", "The Barn Studio", "East of the library", "The curved roof belongs to a studio on the edge of the campus, next to the radio station DZEM.",
             at(129.5, 0, 44), 9, at(124.5, 1.9, 53.5), at(141, 4.4, 33), "https://www.openstreetmap.org/way/170831320"),
    ]


# University Hall is larger than the block that holds it would suggest from outside, so its model stands on its own, out of
# sight below the campus. Visitors enter through the glass doors at the east end of the fourth floor.
HALL = (0.0, -90.0, 0.0)
HALL_DOOR = (58.6, 9.44, -20.2)     # x, height, z of the glass doors in the wall of the east pavilion, facing the court in the west


def library_inside():
    """Stops in the hall of the library, once b_library.py lets visitors in."""
    import relief
    from b_library import OPEN
    if not OPEN: return []
    from b_library_in import STOPS
    put = lambda q: [round(q[0], 2), round(P.LOW + float(relief.lift(q[0], q[1])) + q[2], 2), round(q[1], 2)]; hall, up = STOPS["library_in"], STOPS["gallery"]
    return [stop("library-hall", "Library hall", "NEU Library", "Book walls about ten shelves high stand on both sides of the two-storey hall. It follows a photograph of 2025, and the parts behind the camera are an estimate.", put(hall["at"]), 6, put(hall["camera"]), put(hall["target"]), "https://neu.edu.ph/main/about-us"),
            stop("library-gallery", "Library gallery", "NEU Library", "The split stair leads up to the galleries behind glass railings. What lies along them is an estimate.", put(up["at"]), 5, put(up["camera"]), put(up["target"]), "https://neu.edu.ph/main/about-us")]


def management_inside():
    """Stops in the School of Management: lobby and corridor on the 1st floor, the hall on the 5th. Heights are the building's own, `on` adds its lift."""
    return [
        stop("management-lobby", "Management lobby", "School of Management", "Green glass doors open into the lobby on the 1st floor. The College of Business Administration is on this floor, in room S101. The west side follows a photograph of August 2019, the east side is an estimate.",
             on(-163.4, -0.75, 143.6), 5, on(-165.25, 0.8, 144.87), on(-171.7, 0.25, 143.5), "https://neu.edu.ph/main/about-us"),
        stop("management-corridor", "Corridor", "School of Management", "White walls, black skirting and glossy tiles follow a video of about 2024. The video does not say which floor it shows.",
             on(-155.6, -0.75, 137.97), 5, on(-157.25, 0.7, 137.97), on(-140.0, 0.45, 137.97), "https://www.youtube.com/watch?v=endRlhH-ziY"),
        stop("management-hall", "5th-floor hall", "School of Management", "The hall on the 5th floor hosts assemblies and trainings. Columns, carpet and stage follow photographs of 2026. Its place at the east end is an estimate. The lifts beside the corridor lead up here.",
             on(-140.9, 12.93, 146.6), 6, on(-134.2, 14.53, 146.9), on(-139.0, 14.13, 137.0), "https://neu.edu.ph/main/about-us"),
    ]


def management_rooms():
    room = lambda name, a, b, lights: dict(name=name, min=on(*a), max=on(*b), exposure=1.05, envIntensity=0.55, lights=[dict(position=on(x, y, z), color=c, intensity=i, distance=d) for x, y, z, c, i, d in lights])
    return [
        room("School of Management", (-203.7, -0.85, 133.55), (-129.58, 2.05, 148.05),
             [(-168.5, 1.7, 144.5, "#fff3de", 6.5, 9), (-161.5, 1.7, 144.5, "#fff3de", 6.5, 9), (-196.0, 1.6, 137.97, "#ffffff", 5.5, 9), (-182.0, 1.6, 137.97, "#ffffff", 5.5, 9), (-152.0, 1.6, 137.97, "#ffffff", 5.5, 9), (-139.0, 1.6, 137.97, "#ffffff", 5.5, 9)]),
        room("School of Management, 5th floor", (-157.25, 12.83, 127.29), (-129.58, 15.68, 148.64),
             [(-150.5, 15.3, 137.97, "#ffffff", 5.5, 9), (-140.2, 15.4, 131.3, "#ffffff", 7.5, 10), (-140.2, 15.4, 137.97, "#ffffff", 7.5, 10), (-140.2, 15.4, 144.7, "#ffffff", 7.5, 10), (-133.4, 15.4, 131.3, "#ffffff", 7.5, 10), (-133.4, 15.4, 137.97, "#ffffff", 7.5, 10), (-133.4, 15.4, 144.7, "#ffffff", 7.5, 10)]),
    ]


def management_lift():
    return [
        dict(position=on(-145.69, -0.75, 134.4), radius=1.1, label="Take the lift to the 5th floor", to=dict(position=on(-145.69, 12.93, 136.9), yaw=0.0)),
        dict(position=on(-145.69, 12.93, 134.4), radius=1.1, label="Take the lift to the 1st floor", to=dict(position=on(-145.69, -0.75, 136.9), yaw=0.0)),
    ]


def recreation_inside():
    """Stops in the rooms of the recreation centre. Heights count from the flat model, the building's own lift comes on top."""
    import relief
    low = float(relief.lift(-275.0, 57.0)); up = lambda x, y, z: [x, round(low + y, 2), z]
    return [stop("recreation-hall", "Sports hall", "Central Recreation and Fitness Center", "The hall is on the upper floor. Its partition, stands and court follow photographs, and how the rooms lie to each other is an estimate.",
                 up(-292.0, 3.45, 46.0), 6, up(-293.6, 5.1, 43.1), up(-283.6, 6.1, 73.1), FB + "2169202656512631/"),
            stop("recreation-lanes", "Bowling lanes", "Central Recreation and Fitness Center", "Ten lanes lie on the ground floor. The lanes follow photographs, and their place in the building is an estimate.",
                 up(-274.5, -1.38, 53.4), 5, up(-271.3, 0.37, 56.1), up(-288.6, -0.5, 46.1), FB + "2169202656512631/")]


def recreation_room():
    import relief
    from b_sports import B
    x0, z0, x1, z1 = B["recreation"]["roof"]; low = float(relief.lift(-275.0, 57.0))
    return [dict(name="Recreation centre", min=[round(x0 + 0.4, 2), round(low - 2.2, 2), round(z0 + 0.6, 2)], max=[round(x1 - 0.6, 2), round(low + 15.5, 2), round(z1 - 0.6, 2)], exposure=1.05, envIntensity=0.5, lights=[])]


def library_room():
    import relief
    from b_library import OPEN
    if not OPEN: return []
    from b_library_in import ROOM
    low = P.LOW + float(relief.lift((ROOM["min"][0] + ROOM["max"][0]) / 2, (ROOM["min"][2] + ROOM["max"][2]) / 2)); up = lambda q: [q[0], round(low + q[1], 2), q[2]]
    return [dict(name="Library hall", min=up(ROOM["min"]), max=up(ROOM["max"]), exposure=1.05, envIntensity=0.55, lights=[dict(position=[x, round(low + ROOM["max"][1] - 0.6, 2), z], color="#fff3de", intensity=26.0, distance=16.0) for x in (98.0, 106.0, 114.0) for z in (47.0, 59.0)])]


def utc_inside():
    """Stops in the shops and the cafe of UTC, where b_unlad_in.py has built them."""
    try: from b_unlad_in import STOPS
    except ImportError: return []
    put = lambda q: at(q[0], q[2], q[1]); s, c = STOPS["shop"], STOPS["cafe"]; web = "https://www.facebook.com/UNLADInc/"
    h = STOPS.get("hall")
    hall = [stop("utc-hall", "UTC food hall", "UNLAD Trade Center", "Stalls under small tents and long shared tables fill the court behind the shops. It follows a broadcast picture of October 2025, and the parts outside that picture are an estimate.", put(h["at"]), 5, put(h["camera"]), put(h["target"]), "https://www.youtube.com/live/niIqaxJX3Do")] if h else []
    return [*hall, stop("utc-shops", "UTC shops", "UNLAD Trade Center", "UNLAD Goodwill sells preloved goods here, and Haircuts by UNLAD is next door. Fronts and signs follow photographs, parts of the rooms are an interpretation.", put(s["at"]), 5, put(s["camera"]), put(s["target"]), web),
            stop("utc-cafe", "Embrace Cafe", "UNLAD Trade Center", "The cafe opens onto the food yard. The room follows pictures of the cafe's branch at the university from 2019. Its counter and the number of tables are an estimate.", put(c["at"]), 5, put(c["camera"]), put(c["target"]), web)]


def room_file(): return json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "hall.json")))


def hall():
    h = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "hall.json"))); put = lambda q: [round(a + b, 3) for a, b in zip(q, HALL)]
    room = dict(name="University Hall", min=put(h["min"]), max=put(h["max"]), exposure=h["exposure"], envIntensity=h["envIntensity"], lights=[{**l, "position": put(l["position"])} for l in h["lights"]])
    view = stop("hall", "University Hall", "Main Building, 4th floor", "Raked seats in crimson face a wide timber stage, with a balcony above. The interior follows the university's own photographs.",
                put(h.get("stop", [0, 0, -3.0])), 7, put(h["camera"]["position"]), put(h["camera"]["target"]), NEU)
    return room, view, put


def with_hall(light):
    """University Hall is built and traced by hall.py. Its light joins that of the campus."""
    h = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "hall.json")))
    if light and h.get("light"): light = {**light, "maps": {**light["maps"], "hall": h["light"]}, "indoor": sorted({*light.get("indoor", []), "hall", "hall_d"})}
    return light


CROWD = [f"models/people_{s}_{i}.glb" for i in (1, 2, 3) for s in "fm"]             # everybody but the visitor's two characters, see people_web.py


def walkers():
    """Students on their way: closed loops, out along the points, back beside them. Everybody who stands or sits belongs to events.py."""
    person = {s: cycle([f"{s}{i}" for i in (2, 7, 3, 10, 4, 5, 6)] if s == "f" else [f"m{i}" for i in (2, 7, 3, 4, 11, 5, 6)]) for s in "fm"}

    def loop(model, speed, tint, pts, back=0.9):
        ret = list(LineString(pts).parallel_offset(back, "left").coords)
        if math.dist(ret[0], pts[-1]) > math.dist(ret[-1], pts[-1]): ret.reverse()
        way = LineString(list(pts) + ret).segmentize(3.0).simplify(0).segmentize(3.0)            # a point every three metres follows the bends of the road
        return dict(model=next(person[model]), speed=speed, tint=tint, yaw=0, path=[at(x, 0, z) for x, z in way.coords])

    F, M = "f", "m"
    out = [
        # the posts of the covered walk stand in its middle, at x 11
        loop(F, 1.2, 0.1, [(9.0, 104), (9.0, 62)], 0.8), loop(M, 1.35, 0.6, [(12.9, 64), (12.9, 105), (12.9, 146)], 0.8), loop(F, 1.25, 0.35, [(9.0, 146), (9.0, 108)], 0.8),
        loop(M, 1.3, 0.25, [(-26, 12.3), (30, 12.3), (88, 12.3)], 0.5), loop(F, 1.2, 0.75, [(80, 20.4), (20, 20.4)], 0.5),
        loop(F, 1.25, 0.5, [(-100.2, 8), (-100.2, -20), (-100.2, -47)], 0.8), loop(M, 1.3, 0.85, [(-108, -85), (-108, -40), (-108, 4)], 1.2),
        loop(M, 1.3, 0.4, [(-120, 14.5), (-160, 13.5), (-205, 12.5)], 1.0), loop(F, 1.2, 0.2, [(-118, -97.5), (-180, -97.5), (-221, -97.5)], 1.2),
        loop(F, 1.25, 0.9, [(-300, -121), (-287, -108)], 1.0), loop(M, 1.3, 0.55, [(-43, 185.1), (-30, 185.0), (-15, 184.8)], 0.8),
        loop(F, 1.2, 0.65, [(79.6, 41), (79.6, 66)], 0.9), loop(M, 1.25, 0.15, [(-206, 87.4), (-150, 87.4)], 1.0),
    ]

    def party(who, n, left, behind, tint):
        """A friend who walks with student number n."""
        out.append({k: v for k, v in {**out[n], "model": next(person[who]), "tint": tint, "with": [n, left, behind]}.items() if k != "start"})

    party(F, 3, -0.62, 0.1, 0.45); party(M, 6, 0.62, 0.15, 0.3); party(F, 8, 0.6, 0.0, 0.7); party(F, 7, 0.65, -0.1, 0.5)
    # After class: groups come out of the building, down the front steps and along the upper road, as in the photographs of 2026.
    way = [(1.3, 5.2), (1.3, 13.0), (-3.0, 15.0), (-20.0, 14.7), (-62.0, 14.4), (-90.0, 14.5), (-60.0, 15.6), (-18.0, 15.8), (1.6, 15.4), (2.6, 13.0), (2.6, 5.2)]
    steps = lambda x, z: 0.0 if z >= 11.8 or abs(x) > 6.2 else 1.05 * (11.8 - z) / 0.85 if z > 10.95 else 1.05 if z > 9.8 else 1.05 + 0.87 * (9.8 - z) / 0.9 if z > 8.9 else 1.92
    path = [at(x, steps(x, z), z) for x, z in LineString(way).segmentize(0.8).coords]; L = LineString(way).length
    for start, friends in ((0.02 * L, ((F, 0.62, 0.1), (M, -0.66, 0.25))), (0.14 * L, ((F, 0.6, 0.0),)), (0.31 * L, ((M, 0.64, 0.15), (F, 0.1, 0.95))), (0.55 * L, ((F, -0.62, 0.1),)), (0.9 * L, ((M, 0.6, 0.2),))):
        first = len(out); out.append(dict(model=next(person[M if first % 2 else F]), speed=1.22, tint=0.1 + (start % 1) * 0.8, yaw=0, path=path, start=round(start, 1)))
        for who, left, behind in friends: party(who, first, left, behind, 0.2 + 0.6 * abs(left))
    return out


# ------------------------------------------------------------------ campus map
def footprints():
    """name -> outline of every building of the site plan."""
    out = {}
    for b in P.BUILDINGS.values():
        rects = [b[k] for k in ("walls", "roof", "north", "south", "centre", "east", "west", "front", "hall", "canopy") if isinstance(b.get(k), tuple) and len(b[k]) == 4]
        if "roof" in b and "walls" in b: rects = [b["walls"]]
        rects += [q["walls"] for q in b.get("parts", {}).values()] + list(b.get("wings", ())) + list(b.get("roofs", ())); shape = [box(*r) for r in rects]
        if "length" in b:
            w, l = b["width"] / 2, b["length"] / 2; t = math.radians(b.get("heading", b.get("turn", 0))); c, s = math.cos(t), math.sin(t); cx, cz = b["centre"]
            shape = [Polygon([(cx + u * c + v * s, cz - v * c + u * s) for u, v in ((-w, -l), (w, -l), (w, l), (-w, l))])]
        if shape:
            g = unary_union(shape); g = g.difference(unary_union([box(*r) for r in b.get("courts", ())])) if b.get("courts") else g
            out.setdefault(b["name"], []).extend(getattr(g, "geoms", [g]))
    return out


def ring(r):
    return [[round(x, 1), round(z, 1)] for x, z in list(r.coords)[:-1]]


def campus_map():
    O = b_ground.outlines(); frame = box(*MAP); areas = []
    for kind, names in (("lawn", ("wild", "lawns", "field", "beds", "soil")), ("lot", ("yards", "lots")), ("road", ("roads",)), ("walk", ("walks",))):
        g = unary_union([O[n] for n in names]).intersection(frame).buffer(0.15).simplify(0.5)
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and p.area > 12: areas.append(dict(kind=kind, polygon=ring(p.exterior), holes=[ring(r) for r in p.interiors if Polygon(r).area > 6]))
    covered = [P.BUILDINGS["walk_main"]["line"]] + [((q[0] + q[2]) / 2, q[1], (q[0] + q[2]) / 2, q[3]) for q in (P.BUILDINGS["walk_school"]["roof"],)]
    paths = [[list(p) for p in covered[0]], [[covered[1][0], covered[1][1]], [covered[1][2], covered[1][3]]]]
    buildings = [dict(name=n, polygon=ring(p.exterior)) for n, ps in footprints().items() for p in ps if p.intersects(frame) and p.area > 20]
    return dict(bounds=list(MAP), buildings=buildings, paths=paths, areas=areas)


def data(D):
    S = stops(); room, view, put = hall(); S.insert(next(i for i, s in enumerate(S) if s["id"] == "main") + 1, view); x, y, z = HALL_DOOR
    here = [c for c in CROWD if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", c))]
    import events
    return dict(
        crowd=here, events=events.everything(), traffic=__import__("traffic").data(), spawn=dict(position=at(4.6, 0, 57.5), yaw=math.pi), stops=S, instances=D.instances, npcs=walkers(), map=campus_map(), models=[dict(url="models/hall.glb", position=list(HALL), yaw=0)],
        # weak devices light two lamps at a time, so two strong ones have to do for the whole covered court
        lamps=[dict(position=[x, 7.6, -61.0], color="#fff1dc", intensity=110.0, distance=46.0) for x in (-91.0, -67.0)] +
              [dict(position=[-97.0, 7.3, z], color="#fff1dc", intensity=4.5, distance=14.0) for z in (141.0, 133.0, 125.0, 117.0)] +
              # under the terrace and on the way to it below the upper road
              [dict(position=[x, y, z], color="#fff3de", intensity=i, distance=d) for x, y, z, i, d in ((0.0, -0.5, 17.5, 3.0, 9.0), (0.0, 1.2, 7.0, 4.5, 10.0), (0.0, 1.2, 3.2, 4.5, 9.0), (-4.2, 1.2, 5.0, 3.5, 8.0), (4.2, 1.2, 5.0, 3.5, 8.0))],
        interiors=[dict(name="Gymnasium", min=on(-87.5, 9.0, -36.2), max=on(-58.1, 21.0, -7.0), exposure=1.1, envIntensity=0.5, lights=[]), room,
                   dict(name="Entrance hall", min=[-6.1, -1.1, -7.6], max=[6.1, 2.1, 1.6], exposure=1.05, envIntensity=0.55, lights=[dict(position=[x, 1.6, z], color="#fff3de", intensity=7.0, distance=9.0) for x in (-3.2, 3.2) for z in (-0.8, -5.2)]),
                   dict(name="UNLAD shops", min=[-128.76, 4.87, 160.42], max=[-109.18, 7.63, 164.44], exposure=1.05, envIntensity=0.55, lights=[dict(position=[x, 7.35, 162.4], color="#fff6e8", intensity=8.5, distance=9.0) for x in (-126.4, -121.6, -116.6, -111.6)]),
                   *library_room(), *recreation_room(), *management_rooms(), dict(name="Embrace Cafe", min=[-147.05, 4.82, 171.2], max=[-140.85, 7.76, 181.25], exposure=1.05, envIntensity=0.55, lights=[dict(position=[-144.0, 7.4, z], color="#ffe6c2", intensity=7.0, distance=9.0) for z in (173.6, 176.4, 179.2)])],
        portals=[dict(position=on(-71, -1.35, -2.1), radius=1.8, label="Go up to the gym, 4th floor", to=dict(position=on(-67.3, 9.45, -9.6), yaw=-2.61)),
                 dict(position=on(-67.3, 9.45, -7.7), radius=1.3, label="Go back down", to=dict(position=on(-71, -1.35, 0.6), yaw=0.0)),
                 dict(position=on(x - 1.1, y, z), radius=1.4, label="Enter University Hall", to=dict(position=put(room_file().get("arrive", [0, 0, -2.6, math.pi])[:3]), yaw=room_file().get("arrive", [0, 0, 0, math.pi])[3])),
                 dict(position=put(room_file().get("leave", [0, 0, -0.8])), radius=1.3, label="Back to the 4th floor", to=dict(position=on(x - 1.5, y, z + 2.4), yaw=0.0)),
                 # The corridor of the 4th floor ends at the wall of the gym. Its last door and the lit passage beside the seats lie 4 m apart, with the back of the stand between them.
                 dict(position=on(-57.2, 9.44, -11.4), radius=1.2, label="Enter the gym", to=dict(position=on(-64.0, 9.45, -9.1), yaw=-math.pi / 2)),
                 dict(position=on(-62.6, 9.45, -9.1), radius=0.9, label="4th-floor corridor", to=dict(position=on(-55.9, 9.44, -11.4), yaw=math.pi / 2)),
                 *management_lift()])


def check():
    """Every stop and every student must stand on open ground."""
    open_air = [P.BUILDINGS[k]["name"] for k in ("walk_main", "walk_school", "walk_bridge", "gate", "covered_court", "unlad")]
    solid = unary_union([p for n, ps in footprints().items() if n not in open_air for p in ps]); walk = b_ground.outlines()["extent"]; bad = 0
    for what, pts in [(s["id"], [s["position"]]) for s in stops()] + [(f"walker {i}", w["path"]) for i, w in enumerate(walkers())]:
        line = LineString([(p[0], p[2]) for p in pts]) if len(pts) > 1 else Polygon([(pts[0][0] + a, pts[0][2] + b) for a, b in ((-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2))])
        inside, off = line.intersection(solid), line.difference(walk)
        if inside.length > 0.3 or off.length > 0.3: bad += 1; print(what, "in a building:", round(inside.length, 1), "off the ground plan:", round(off.length, 1))
    print("checked,", bad, "to look at")


if __name__ == "__main__":
    check()
