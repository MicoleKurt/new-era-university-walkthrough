"""Where everything on the campus stands.

Campus frame, metres: x runs east along the Main Building facade, z runs south towards Central Avenue, y is up.
The origin is the foot of the main entrance. The whole campus sits 2 degrees off true north, so the frame is turned with it.

Outlines come from OpenStreetMap (ODbL) and Google Open Buildings v3 (CC BY 4.0), storeys from published photographs, and
heights from Open Buildings 2.5D Temporal (CC BY 4.0) checked against shadow lengths and storey counts.
`walls` = x0, z0, x1, z1 of the outer walls. `roof` = the same for the roof edge.
"""
import math
from functools import lru_cache

LAT0, LON0 = 14.6639296, 121.0580764
_KX, _KY, _T = 111320 * math.cos(math.radians(LAT0)), 110574, math.radians(2.0)


def from_lat_lon(lat, lon):
    a, b = (lon - LON0) * _KX + 2 - 3.4, -(lat - LAT0) * _KY - 25.5 + 2.3
    return a * math.cos(_T) + b * math.sin(_T), -a * math.sin(_T) + b * math.cos(_T)


LOW = -1.5      # rotunda, driveway, both car parks and the library stand below the road in front of the Main Building
ROTUNDA = (-0.4, 41.9, 7.75)


def _ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# The road below the retaining wall dips in front of the stairs and climbs eastwards (heights above LOW at x). Measured in four photographs.
_DIP = ((-28, 0.0), (-12, -0.55), (9, -0.55), (12, -0.48), (17, -0.08), (23, 0.25), (32, 0.55), (45, 0.88), (60, 1.10), (80, 1.20), (94, 1.30), (100, 1.25), (107, 0.98), (113, 0.67), (120, 0.29), (126, 0.08), (132, 0.0))


@lru_cache(None)
def _dip(i, j):
    """Difference from LOW at a corner of the 4 m grid."""
    x, z = 4 * i, 4 * j
    if x <= -28 or x >= 132 or z > 60: return 0.0
    n = next(n for n in range(len(_DIP) - 1) if x <= _DIP[n + 1][0]); (a, p), (b, q) = _DIP[n], _DIP[n + 1]
    w = _ease((x - 13) / 6)      # 0 round the rotunda, 1 in the car park and on the lower road
    end = 56 - 16 * _ease((x - 73) / 12)
    return (p + (q - p) * (x - a) / (b - a)) * ((1 - _ease((z - 41) / 12)) * (1 - w) + (1 - _ease((z - 30) / (end - 30))) * w)


def lower(x, z):
    """Road level everywhere but on the embankment in front of the Main Building; linear between the corners of a 4 m grid."""
    u, v = x / 4, z / 4; i, j = math.floor(u), math.floor(v)
    if not (-8 <= i < 33 and 4 <= j < 15): return LOW
    u -= i; v -= j
    return LOW + (_dip(i, j) * (1 - u) + _dip(i + 1, j) * u) * (1 - v) + (_dip(i, j + 1) * (1 - u) + _dip(i + 1, j + 1) * u) * v


def ground(x, z):
    """Road level. The campus lies at LOW. The road in front of the Main Building is an embankment that climbs to 0 at the entrance
    steps, held by a retaining wall in the south (z 21.25); in the north it falls behind a parapet (z 11.55) as a planted bank to
    the lane at the foot of the wings. Kerbs, walks and lawns stand higher: see b_ground.level."""
    if z > 21.25: return lower(x, z)
    e = min(_ease((x + 29.4) / 19.4), _ease((133 - x) / 39))      # how far the road has climbed at x: 0 to 1
    if e > 0:
        if z >= 11.55 or (abs(x) < 6.45 and 2.4 <= z): return LOW * (1 - e)
        if 9.4 < z and abs(x) > 10.4: return LOW + max(0.0, -LOW * e - 0.25) * min(1.0, (z - 9.4) / 2.0)
    return LOW


BUILDINGS = dict(
    # ---- the university
    main=dict(name="Main Building", eave=13.4, floors=3.5, parts=dict(
        entrance=dict(walls=(-9.8, -10.0, 9.8, 0.0), top=16.0), front_west=dict(walls=(-63.4, -10.5, -9.8, 0.0)), front_east=dict(walls=(9.8, -10.5, 64.7, 0.0)),
        tower_west=dict(walls=(-67.2, -5.0, -63.4, 2.0), top=15.3), tower_east=dict(walls=(64.7, -5.0, 68.4, 2.0), top=15.3),
        pavilion_west=dict(walls=(-87.5, -36.2, -58.1, -7.0), eave=17.3, top=21.7, roof=(-89.5, -38.2, -56.1, -5.0)),
        pavilion_east=dict(walls=(58.6, -32.8, 84.6, -7.2), eave=17.4, top=21.2, roof=(56.6, -34.8, 86.6, -5.2)),
        annex_west=dict(walls=(-93.0, -9.0, -76.0, 1.7), top=5.0),
        back_west=dict(walls=(-63.4, -43.3, 6.4, -31.6)), back_east=dict(walls=(10.8, -40.0, 64.7, -28.7)),
        tower_back_west=dict(walls=(-67.0, -45.3, -63.4, -38.7), top=15.6), tower_back_mid=dict(walls=(6.4, -45.0, 10.8, -36.0), top=15.6), tower_back_east=dict(walls=(64.5, -42.0, 68.8, -36.0), top=15.6),
        hall=dict(walls=(-11.1, -37.0, 11.6, -10.5)), cross_east=dict(walls=(22.5, -29.5, 43.4, -11.0))),
        courts=((-52.9, -31.6, -11.1, -11.7), (11.6, -28.7, 22.5, -11.7), (43.4, -28.7, 53.9, -11.7))),
    integrated_b=dict(name="Integrated School, Building B", eave=14.6, floors=4, walls=(-215.0, -91.6, -117.4, -59.2), roof=(-216.9, -93.5, -115.5, -57.3),
                      wings=((-228.6, -84.3, -215.0, -66.4), (-117.4, -84.1, -112.9, -66.4)), courts=((-201.0, -80.8, -176.3, -69.8), (-155.8, -80.8, -135.7, -69.8))),
    integrated_a=dict(name="Integrated School, Building A", eave=18.0, floors=5, walls=(-214.6, -37.8, -116.8, -5.7), roof=(-216.5, -39.7, -114.9, -3.8),
                      wings=((-228.1, -30.8, -214.6, -12.9), (-116.8, -30.4, -112.3, -12.7)), courts=((-200.6, -27.3, -175.9, -16.3), (-155.3, -27.3, -135.2, -16.3))),
    integrated_court=dict(name="Integrated School, west block", eave=15.2, floors=4, top=17.0, walls=(-242.4, -61.4, -225.3, -35.8), roof=(-244.0, -63.0, -223.7, -34.2)),
    integrated_stage=dict(name="Integrated School, ramp tower", eave=14.1, top=14.9, floors=4, walls=(-130.4, -57.0, -120.8, -44.8), roof=(-131.8, -58.0, -119.5, -43.5), apron=(-134.0, -57.5, -112.0, -41.0)),
    kiosks=dict(name="Canteen kiosks", top=3.2, rows=((-161.3, 2.8, -152.5, 10.7, "red"), (-151.3, 2.8, -140.5, 10.7, "red"), (-139.5, 2.8, -128.0, 10.7, "grey"), (-125.5, 3.5, -117.0, 10.7, "red"), (-115.0, 4.0, -111.8, 10.7, "white"))),
    covered_court=dict(name="NEU Covered Court (gymnasium)", eave=8.0, top=10.6, walls=(-98.6, -72.0, -61.3, -49.8), roof=(-99.2, -72.6, -60.7, -49.2)),
    professional=dict(name="Professional Schools Building", eave=18.0, top=26.0, floors=5, centre=(-269.5, -164.0), length=86.0, width=26.0, heading=33.5),
    management=dict(name="School of Management", eave=15.6, floors=5, walls=(-202.0, 128.2, -130.7, 147.3), roof=(-204.0, 126.4, -128.7, 149.1)),
    management_annex=dict(name="School of Management annex", eave=6.0, top=8.2, walls=(-176.4, 98.9, -143.6, 111.8), roof=(-177.6, 97.7, -142.4, 113.0)),
    management_flat=dict(name="School of Management flat-roofed annex", top=4.6, walls=(-205.8, 96.8, -182.2, 114.8)),
    library=dict(name="NEU Library", eave=12.0, floors=2, walls=(85.0, 37.3, 124.5, 69.0), base=LOW),
    lokal=dict(name="Lokal ng New Era University (INC chapel)", centre=(-182.6, 53.7), width=11.4, length=22.5, turn=9.5, eave=5.6, ridge=9.4, spires=13.6,
               lot=((-199.0, 33.0), (-199.4, 73.0), (-169.5, 79.5), (-163.0, 40.0), (-164.5, 27.5), (-193.5, 27.5)),
               shelters=((-193.8, 49.3), (-192.4, 43.6), (-195.6, 58.9), (-196.0, 64.3), (-169.8, 53.0), (-171.0, 62.1), (-171.9, 68.0)), shelter=4.4, office=(-171.8, 37.4, -164.6, 51.1), rear_house=(-193.5, 28.6, -186.5, 33.6)),
    recreation=dict(name="Central Recreation and Fitness Center", eave=11.0, top=15.0, walls=(-317.0, 40.0, -264.0, 74.3), roof=(-317.6, 39.3, -263.5, 74.9)),
    recreation_shed_n=dict(name="Shed north of the recreation centre", eave=4.6, top=6.2, roof=(-259.0, 32.0, -227.3, 51.4)),
    recreation_shed_s=dict(name="Green hip-roofed shed east of the recreation centre", eave=4.6, top=8.0, roof=(-259.0, 60.5, -225.3, 78.0)),
    stage=dict(name="Open field stage", top=5.0, roof=(-193.4, -110.8, -176.7, -103.7)),
    walk_main=dict(name="Covered walk from the gate to the rotunda", top=3.3, width=5.3, line=((10.95, 149), (11.0, 56.3), (15.7, 54.05), (18.4, 49.75), (19.6, 44.65), (19.8, 39.5), (19.95, 34.5), (20, 31.3))),
    walk_school=dict(name="Covered walk beside the Integrated School", top=3.5, roof=(-102.4, -50.5, -98.1, 11.7)),
    walk_bridge=dict(name="Covered link between the school and the Main Building", top=4.6, roof=(-104.6, -25.5, -92.0, -19.0)),
    gate=dict(name="Main gate", canopy=(-9.0, 160.0, 7.9, 168.4), hall=(7.9, 151.9, 20.4, 171.9), east=(20.4, 150.0, 29.7, 174.0), porch=((7.9, 172.0), (17.6, 172.0), (17.6, 181.0), (13.0, 181.0)), top=5.0, base=LOW),
    # ---- beside the campus
    unlad=dict(name="UNLAD Trade Center", eave=3.4, top=4.6, west=(-110.7, 111.5, -104.1, 160.0), north=(-110.7, 111.5, -89.3, 117.7), east=(-94.7, 111.5, -88.7, 150.0), link=(-140.0, 160.0, -110.2, 166.0), front=(-153.6, 161.2, -140.7, 181.4), court=(-104.1, 117.7, -94.7, 149.0)),
    hall_lokal=dict(name="Grey hall east of the Lokal", eave=9.6, top=11.6, roof=(-158.8, 38.0, -124.8, 78.0), annex=(-124.0, 38.4, -112.1, 51.4), strip=(-165.0, 61.0, -160.4, 77.4)),
    ministry=dict(name="College of Evangelical Ministry (School for Ministers)", eave=22.0, floors=6, north=(-321.0, 97.7, -242.6, 119.2), south=(-321.1, 128.0, -242.3, 149.0), centre=(-292.3, 128.0, -269.3, 150.7), porch=(-292.0, 150.5, -273.0, 155.8), parking=(-233.0, 95.0, -226.3, 151.5), long_shed=(-319.6, 78.7, -232.4, 85.0), gate_w=(-320.6, 175.0, -313.4, 182.8), gate_e=(-251.6, 173.8, -244.4, 181.8)),
    brown=dict(name="Brown-roofed building north of the recreation centre", eave=15.0, floors=4, roofs=((-324.8, -33.0, -286.0, -12.0), (-325.6, -7.5, -286.8, 14.0))),
    warehouse=dict(name="Grey sheds west of the Integrated School", top=8.0, roof=(-322.0, -89.0, -262.0, -53.0)),
    water_tower=dict(name="Water tower", at=(-262.0, -2.0), top=25.0, tank=3.6),
    barn=dict(name="The Barn Studio", eave=5.3, top=7.15, roof=(135.7, 27.8, 155.2, 51.5)),
    dzem=dict(name="CEBSI and DZEM radio", top=9.0, roof=(151.0, 53.5, 170.0, 67.0)),
    dorm_4=dict(name="NEU Dorm 4", eave=14.5, floors=4, centre=(-115.0, -200.0), length=56.0, width=25.0, heading=-49.0),
)

# Central Avenue: kerb to kerb, falling 0.6 degrees across the frame
AVENUE = dict(name="Central Avenue", north=((-420, 189.9), (0, 186.3), (200, 184.6)), width=14.4, lanes=4)


def avenue(x):
    """North kerb of Central Avenue at x."""
    return 186.3 - 0.0088 * x
