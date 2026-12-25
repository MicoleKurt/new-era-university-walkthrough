"""Trees, palms, shrubs and hedges of the campus, and where each of them stands.

`hires(kind)` gives detailed models for Blender, `web(kind)` light ones for the browser, `cover()` real grass and litter near a
camera. `build(K, D)` places everything listed in plants.json. The growing itself is in trees.py; finished plants are kept in
blender/.assets/plants and grown again only when their recipe changes.
"""
import hashlib
import inspect
import json
import math
import os
import sys
import time

import bpy
import numpy as np

import assets
import trees

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = 16        # raise by one after a change in the shared part of trees.py that should regrow every plant

CARDS = ""       # version of the photographed cards; a new name has them taken again

DRY = dict(col=("#8d954e", "#c4b978"), dry=0.34, n=420, h=(0.02, 0.055))
GOLD = dict(col=("#8f9f2a", "#dcd24c"), fresh=0.45, leaf=(0.032, 0.05), core="#23260c", mat="leaf_matt")
PURPLE = dict(col=("#3a1726", "#7a3550"), fresh=0.3, leaf=(0.03, 0.048), cell="small", core="#10070b", mat="leaf_matt")
BALL_GOLD = dict(GOLD, n=11000)
BALL_RED = dict(tips=("#b2512c", 0.85), leaf=(0.034, 0.05), lw=0.36, n=12000, fresh=0.05)
DOME = dict(size=(0.92, 0.88, 0.62), n=21000, leaf=(0.042, 0.062), col=("#41672a", "#8fb03c"), fresh=0.28, stems=5, bumps=0.05, fuzz=0.035, shoots=90)
HEDGE = dict(kind="hedge", size=(0.55, 0.70), n=19000, leaf=(0.021, 0.034), bumps=0.040, fuzz=0.026, shoots=48, holes=0.10)
SANTAN = dict(H=0.95, R=0.6, stems=18, leaf=(0.06, 0.10), lw=0.42, col=("#33591f", "#74983a"), fresh=0.1, flowers=("#d4401c", 0.055, 0.35, 26))
BUSHY = dict(stems=34, nodes=7, bare=0.08, leaf=(0.055, 0.09), per=(8, 14), wild=0.18, fresh=0.24)
WILD = dict(H=1.3, R=0.9, stems=26, col=("#4a6e2c", "#8fa84a"), leaf=(0.07, 0.13), wild=0.5, mat="leaf_matt", bare=0.10, per=(6, 10), nodes=7)
TI = dict(H=1.9, R=0.42, stems=8, leaf=(0.26, 0.40), lw=0.17, cell="long", col=("#3d2a22", "#7c2f36"), fresh=0.35, per=(12, 18), nodes=4, shape="lance", sag=0.7, spread=(0.35, 1.7), bare=0.35, stalk=0.22)
WILLOW = dict(H=2.75, R=1.15, stems=30, leaf=(0.10, 0.16), lw=0.17, cell="long", col=("#4c7030", "#8fae4c"), fresh=0.3, per=(12, 18), nodes=8, sag=1.5, curl=0.9, bare=0.12, stalk=0.22, wild=0.35)
COVER_GOLD = dict(H=0.24, n=260, leaf=(0.028, 0.045), lw=0.5, cell="gloss", col=("#8f9f2a", "#d8d04a"), fresh=0.4)
COVER_GREEN = dict(H=0.30, n=240, leaf=(0.05, 0.08), lw=0.42, cell="gloss", col=("#3f6a28", "#86a83c"), fresh=0.2)

# kind -> recipe, options of each variant, and the kind that supplies its boughs
KINDS = {
    "mango": (trees.mango, [dict(), dict(H=8.8, R=5.0, trunk=0.22), dict(H=10.0, R=5.9, fork=2.2, trunk=0.28, pale=True), dict(H=9.0, R=5.6, fork=1.4, trunk=0.27), dict(H=9.9, R=5.1, fork=2.5, trunk=0.23)], "mango_bough"),
    "mango_big": (trees.mango, [dict(H=12.6, R=8.3, fork=2.2, trunk=0.42, floor=2.9, low=-0.6), dict(H=11.8, R=7.8, fork=1.6, trunk=0.38, floor=2.8, low=-0.6, pale=True)], "mango_bough"),
    "mango_young": (trees.mango, [dict(H=6.2, R=3.1, fork=1.9, trunk=0.12, floor=1.7), dict(H=6.8, R=3.5, fork=2.0, trunk=0.14, floor=1.8)], "mango_bough"),
    # pruned higher, for trees that stand below the road they shade
    "mango_high": (trees.mango, [dict(H=11.2, R=5.2, fork=3.2, trunk=0.25, floor=3.7), dict(H=10.4, R=4.7, fork=3.0, trunk=0.22, floor=3.6), dict(H=11.6, R=4.9, fork=2.7, trunk=0.24, floor=3.7), dict(H=10.8, R=5.0, fork=3.4, trunk=0.23, floor=3.7)], "mango_bough"),
    "mango_big_high": (trees.mango, [dict(H=13.2, R=7.8, fork=2.8, trunk=0.40, floor=3.8, low=-0.6), dict(H=12.6, R=7.4, fork=2.4, trunk=0.37, floor=3.7, low=-0.6)], "mango_bough"),
    "narra_high": (trees.narra, [dict(H=10.4, R=4.8, fork=3.2, trunk=0.22, floor=3.6), dict(H=10.9, R=4.5, fork=2.9, trunk=0.21, floor=3.6)], "narra_bough"),
    "mahogany_high": (trees.mahogany, [dict(H=9.8, R=3.1, fork=3.3, trunk=0.15, floor=3.4)], "mahogany_bough"),
    "rain_tree": (trees.rain_tree, [dict(), dict(H=11.5, R=8.0, trunk=0.36)], "rain_bough"),
    # dry season: thin crowns with bare twigs
    "rain_tree_dry": (trees.rain_tree, [dict(bare=0.8, full=1.3), dict(H=11.5, R=8.0, trunk=0.36, bare=0.55, full=1.3)], "rain_bough"),
    "narra_dry": (trees.narra, [dict(bare=0.8, full=1.35), dict(H=9.8, R=5.4, trunk=0.26, bare=0.5, full=1.35)], "narra_bough"),
    "narra": (trees.narra, [dict(), dict(H=9.8, R=5.4, trunk=0.26), dict(H=10.6, R=5.8, fork=1.9, trunk=0.30)], "narra_bough"),
    "narra_young": (trees.narra, [dict(H=7.2, R=3.7, fork=2.0, trunk=0.13, floor=1.9), dict(H=7.8, R=3.5, fork=2.3, trunk=0.12, floor=1.9), dict(H=6.8, R=3.8, fork=1.7, trunk=0.13, floor=1.8)], "narra_bough"),
    "mahogany": (trees.mahogany, [dict(), dict(H=9.8, R=4.1, trunk=0.20)], "mahogany_bough"),
    "mahogany_young": (trees.mahogany, [dict(H=7.2, R=2.9, fork=2.1, trunk=0.11, floor=1.6)], "mahogany_bough"),
    "talisay": (trees.talisay, [dict(), dict(H=6.8, R=3.6, tiers=6, trunk=0.13)], "talisay_branch"),
    "talisay_big": (trees.talisay, [dict(H=13.0, R=6.4, trunk=0.27, tiers=8, r0=5.4), dict(H=11.6, R=5.6, trunk=0.23, tiers=7, r0=5.4)], "talisay_branch_big"),
    "mantaly": (trees.mantaly, [dict(R=2.1), dict(H=4.0, R=1.8, tiers=5), dict(H=5.6, R=2.3, tiers=7)], "mantaly_branch"),
    "small_tree": (trees.small_tree, [dict(), dict(H=3.8, R=1.3), dict(H=5.4, R=2.1, trunk=0.085)], "small_bough"),
    "small_tree_high": (trees.small_tree, [dict(H=5.6, R=1.8, fork=2.3, trunk=0.07, floor=2.0), dict(H=6.2, R=2.1, fork=2.4, trunk=0.08, floor=2.1)], "small_bough"),
    "airy_tree": (trees.airy_tree, [dict(), dict(H=6.6, R=2.7, trunk=0.08)], "airy_bough"),
    "mast_tree": (trees.mast_tree, [dict(H=4.6, R=0.66, trunk=0.055, bare=0.25, fresh=0.3), dict(H=5.2, R=0.64, trunk=0.06, bare=0.20), dict(H=4.1, R=0.66, trunk=0.055, bare=0.30, fresh=0.45, density=90), dict(H=4.8, R=0.58, trunk=0.05, bare=0.17), dict(H=3.9, R=0.70, trunk=0.055, bare=0.34, fresh=0.2, density=95)], None),
    "mast_young": (trees.mast_tree, [dict(H=3.0, R=0.48, trunk=0.03, density=95), dict(H=3.3, R=0.44, trunk=0.03, density=95)], None),
    "banana": (trees.banana, [dict(), dict(stems=2, H=1.8, L=1.7)], None),
    "bamboo": (trees.bamboo, [dict()], None),
    "palm_royal": (trees.palm_royal, [dict(), dict(H=7.6, L=3.5), dict(H=5.0, L=3.1, n=14), dict(H=6.8, L=3.3, n=13), dict(H=5.8, L=3.5, n=16)], None),
    "palm_royal_tall": (trees.palm_royal, [dict(H=10.4, L=3.4, r=0.22), dict(H=11.6, L=3.5, r=0.23), dict(H=9.6, L=3.3, n=13, r=0.21)], None),
    "palm_foxtail": (trees.palm_foxtail, [dict(), dict(H=4.2, n=9), dict(H=5.6, n=11)], None),
    "palm_foxtail_low": (trees.palm_foxtail, [dict(H=1.9, L=2.3, n=12, r=0.13, old=0.35), dict(H=1.5, L=2.1, n=11, r=0.12, old=0.3)], None),
    "palm_coconut": (trees.palm_coconut, [dict(), dict(H=7.2, n=24)], None),
    "palm_triangle": (trees.palm_triangle, [dict(), dict(L=2.4, n=18)], None),
    "palm_triangle_tall": (trees.palm_triangle, [dict(H=2.2, L=3.1, n=24), dict(H=1.9, L=3.0, n=22)], None),
    "palm_fan": (trees.palm_fan, [dict(), dict(H=1.3, n=22)], None),
    "palm_clump": (trees.palm_clump, [dict(), dict(stems=6, H=1.8)], None),
    # clipped shapes: a ball is about a metre wide, a hedge piece a metre long; sizes come from the scale
    "ball_green": (trees.clipped, [dict(n=21000, leaf=(0.020, 0.032)), dict(size=(0.52, 0.48, 0.40), n=20000, leaf=(0.020, 0.032)), dict(size=(0.46, 0.50, 0.52), thin=0.55, n=20000, leaf=(0.020, 0.033)), dict(size=(0.50, 0.53, 0.44), n=20000, leaf=(0.020, 0.032), holes=0.25, bumps=0.045)], None),
    "ball_gold": (trees.clipped, [dict(BALL_GOLD), dict(BALL_GOLD, size=(0.48, 0.52, 0.40))], None),
    "ball_red": (trees.clipped, [dict(BALL_RED), dict(BALL_RED, size=(0.5, 0.46, 0.55))], None),
    "dome_green": (trees.clipped, [dict(DOME, lift=0.55), dict(DOME, lift=0.75, size=(0.98, 0.82, 0.56))], None),
    "dome_gold": (trees.clipped, [dict(DOME, **{**GOLD, "leaf": (0.036, 0.055)}, size=(0.80, 0.80, 0.34), lift=1.25, n=11000, stems=6)], None),
    "dome_pale": (trees.clipped, [dict(DOME, lift=1.05, size=(0.72, 0.68, 0.42), n=9000, col=("#8fa047", "#e4e6a8"), fresh=0.55, cell="small", mat="leaf_matt", stems=2, core="#262b14", leaf=(0.032, 0.048))], None),
    "hedge_green": (trees.clipped, [dict(HEDGE), dict(HEDGE, thin=0.6), dict(HEDGE, holes=0.36, bumps=0.048), dict(HEDGE, holes=0.0, fresh=0.2)], None),
    "hedge_low": (trees.clipped, [dict(HEDGE, size=(0.42, 0.38), n=13500), dict(HEDGE, size=(0.42, 0.38), n=13500, thin=0.45), dict(HEDGE, size=(0.42, 0.38), n=13000, holes=0.36)], None),
    "hedge_gold": (trees.clipped, [dict(HEDGE, **GOLD), dict(HEDGE, **GOLD, thin=0.6)], None),
    "hedge_purple": (trees.clipped, [dict(HEDGE, **PURPLE), dict(HEDGE, **PURPLE, thin=0.6)], None),
    "bush_green": (trees.bush, [dict(BUSHY), dict(BUSHY, H=1.4, R=0.85, stems=46), dict(BUSHY, H=0.85, R=0.62, stems=28), dict(BUSHY, H=1.2, R=0.75, stems=38, fresh=0.45, leaf=(0.06, 0.10))], None),
    "bush_santan": (trees.bush, [dict(SANTAN), dict(SANTAN, H=1.25, R=0.75, stems=22)], None),
    "bush_gold": (trees.bush, [dict(H=0.75, R=0.5, stems=16, leaf=(0.045, 0.07), col=("#93a02c", "#d6cf4a"), fresh=0.5), dict(H=1.0, R=0.6, stems=20, leaf=(0.045, 0.07), col=("#8a9c2c", "#d2cc48"), fresh=0.4)], None),
    "bush_pale": (trees.bush, [dict(H=0.95, R=0.65, stems=22, leaf=(0.06, 0.09), col=("#7e9a52", "#e2e4b0"), fresh=0.6, mat="leaf_matt", cell="broad")], None),
    "bush_wild": (trees.bush, [dict(WILD), dict(WILD, H=1.8, R=1.1, stems=34), dict(WILD, H=1.0, R=0.9, stems=20, cell="broad", leaf=(0.10, 0.17), lw=0.55)], None),
    # shrubs between the school blocks, one variant each so that measured heights hold (1.3, 1.4 and 1.8 m)
    "shrub_dark": (trees.bush, [dict(H=1.10, R=0.95, stems=22, leaf=(0.16, 0.26), lw=0.42, cell="broad", col=("#2c4a20", "#5b7a34"), fresh=0.08, per=(7, 11), nodes=5, shape="ovate", sag=0.9, curl=1.0, bare=0.1, wild=0.3)], None),
    "shrub_bright": (trees.bush, [dict(H=1.25, R=0.6, stems=24, leaf=(0.06, 0.10), col=("#4f8a26", "#9cc63e"), fresh=0.45, nodes=6, bare=0.08)], None),
    "shrub_lime": (trees.bush, [dict(H=1.62, R=0.7, stems=26, leaf=(0.06, 0.10), col=("#7c9a2c", "#c9d44c"), fresh=0.5, nodes=7, bare=0.1)], None),
    "ti_plant": (trees.bush, [dict(TI), dict(TI, H=1.75, R=0.45, stems=9)], None),
    "bush_willow": (trees.bush, [dict(WILLOW), dict(WILLOW, H=2.5, R=1.0, stems=24)], None),
    "bush_lance": (trees.bush, [dict(WILLOW, H=1.8, R=0.8, stems=20, col=("#33561f", "#6f9336"), sag=0.7)], None),
    "grass_clump": (trees.tallgrass, [dict(H=0.70, R=0.75, n=520, col=("#5f8a2c", "#a6bd4c"), dry=0.06, heads_=4)], None),
    "croton": (trees.croton, [dict(cells=(0, 1, 1), lw=0.44), dict(cells=(3, 1, 1), H=0.82, lw=0.42), dict(cells=(1, 0, 0), H=0.62, stems=7, lw=0.46), dict(cells=(1, 3, 1), H=0.70, lw=0.44), dict(cells=(4, 3, 3), H=0.78, lw=0.42)], None),
    "swordplant": (trees.swordplant, [dict(), dict(heads_=3, H=0.9)], None),
    "agave": (trees.agave, [dict(), dict(n=20, L=0.5)], None),
    "cover_purple": (trees.patch, [dict(), dict(H=0.36)], None),
    "cover_gold": (trees.patch, [dict(COVER_GOLD), dict(COVER_GOLD, H=0.30)], None),
    "cover_green": (trees.patch, [dict(COVER_GREEN), dict(COVER_GREEN, H=0.40)], None),
    "rotunda_green": (trees.patch, [dict(COVER_GREEN, H=0.52, W=1.1, D=1.0, n=300, leaf=(0.06, 0.10)), dict(COVER_GREEN, H=0.60, W=1.1, D=1.0, n=280, leaf=(0.06, 0.10))], None),
    "stage_weed": (trees.patch, [dict(H=0.17, W=0.26, D=0.24, n=26, leaf=(0.035, 0.065), lw=0.46, cell="gloss", col=("#5f8436", "#a9c35a"), fresh=0.45), dict(H=0.23, W=0.24, D=0.22, n=20, leaf=(0.04, 0.08), lw=0.38, cell="broad", col=("#587c33", "#a3bb52"), fresh=0.35), dict(H=0.12, W=0.30, D=0.24, n=30, leaf=(0.03, 0.05), lw=0.5, cell="gloss", col=("#668a3a", "#b0c766"), fresh=0.5)], None),
    "weeds": (trees.weeds, [dict(), dict(R=1.2, H=0.85, n=400), dict(R=0.9, H=0.5, n=260, broad=0.25)], None),
    "bougainvillea": (trees.bougainvillea, [dict(), dict(H=1.6, R=1.0, canes=17)], None),
}
# what cover() strews round the camera
GROUND = {
    "turf": (trees.turf, [dict(h=(0.04, 0.13), n=560, dry=0.05), dict(dry=0.10), dict(dry=0.22), dict(h=(0.025, 0.06), dry=0.4), dict(DRY, dry=0.6, n=460), dict(DRY, dry=0.8, n=300, h=(0.015, 0.045))]), "turf_far": (trees.turf, [dict(W=1.0, n=900, w=0.013, shape="kite", weeds_=0, dry=0.06), dict(W=1.0, n=850, w=0.013, shape="kite", dry=0.2, weeds_=0), dict(W=1.0, n=700, w=0.013, shape="kite", dry=0.45, weeds_=0), dict(DRY, W=1.0, n=520, w=0.013, shape="kite", dry=0.75, weeds_=0)]), "turf_dry": (trees.turf, [dict(DRY, dry=0.15, n=520, h=(0.025, 0.075)), dict(DRY), dict(DRY, dry=0.6), dict(DRY, n=300, dry=0.8)]), "turf_dry_far": (trees.turf, [dict(DRY, W=1.0, n=700, w=0.013, shape="kite", dry=0.15, weeds_=0), dict(DRY, W=1.0, n=620, w=0.013, shape="kite", dry=0.45, weeds_=0), dict(DRY, W=1.0, n=480, w=0.013, shape="kite", dry=0.8, weeds_=0)]),
    "tuft": (trees.tallgrass, [dict(H=0.20, R=0.10, n=60, heads_=1), dict(H=0.28, R=0.12, n=70, heads_=2)]), "joint": (trees.jointweed, [dict(), dict(n=9, broad=0.8), dict(n=22, broad=0.1), dict(n=6, broad=1.0, H=0.03)]), "tall": (trees.tallgrass, [dict(), dict(H=1.0, R=0.26, n=140), dict(H=0.55, n=110, dry=0.3)]), "fallen": (trees.fallen, [dict(), dict(n=14, twigs_=1), dict(n=5, twigs_=4), dict(n=20, R=0.8)]), "rubbish": (trees.rubbish, [dict(k=i) for i in range(4)]),
}
SCANS = {"weed": ("weed_plant_02", "_LOD1", 1.6), "fern": ("fern_02", "", 0.75), "sedge": ("grass_medium_01", "medium_%_LOD1", 1.0)}
PARTS = {**{k: (getattr(trees, k), [dict(i=i) for i in range(12)]) for k in ("mango_bough", "rain_bough", "narra_bough", "mahogany_bough", "small_bough", "airy_bough")},
         "talisay_branch": (trees.talisay_branch, [dict(i=i) for i in range(4)]), "talisay_branch_big": (trees.talisay_branch, [dict(i=i, L=5.4) for i in range(4)]), "mantaly_branch": (trees.mantaly_branch, [dict(i=i) for i in range(5)])}


# ------------------------------------------------------------------ materials for renders
def _new(name):
    m = bpy.data.materials.get(name)
    if m: return m, None, None, None
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    return m, nt, nt.nodes["Principled BSDF"], nt.nodes["Material Output"]


def leaf_material(name, rough=0.42, spec=0.5, through=0.42):
    """Leaf from the atlas times the colour stored on the plant; light shines through, the underside is paler and duller."""
    m, nt, b, out = _new(name)
    if nt is None: return m
    from look import N
    n = N(nt); tint = nt.nodes.new("ShaderNodeAttribute"); tint.attribute_name = "tint"; uv = nt.nodes.new("ShaderNodeUVMap")
    t = n.image(trees.atlas(), uv.outputs[0], box=False); d = n.scale(t, 2.0); mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; n.put(mul.inputs[0], d); n.put(mul.inputs[1], tint.outputs[0]); info = nt.nodes.new("ShaderNodeObjectInfo"); geo = nt.nodes.new("ShaderNodeNewGeometry"); back, one = geo.outputs["Backfacing"], geo.outputs["Random Per Island"]
    # boughs differ in hue and brightness, and so do whole trees: slow noise over the place of the bough
    slow = n.noise(n.scale(info.outputs["Location"], 0.11), 1.0, 2.0, 0.5); own = info.outputs["Random"]; warm = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", slow, 0.5), 3.2), n.math("MULTIPLY", n.math("SUBTRACT", own, 0.5), 0.9)); warm = n.ramp(warm, -1.0, 1.0)
    tree = nt.nodes.new("ShaderNodeAttribute"); tree.attribute_type = "INSTANCER"; tree.attribute_name = "crown"          # hue, tone and share of brown of the whole tree, from _own_crown()
    each = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(each.inputs[0], tree.outputs["Vector"])
    col = n.mix(1.0, mul.outputs[0], n.mix(warm, (0.86, 0.98, 1.06, 1), (1.36, 1.10, 0.90, 1)), "MULTIPLY"); light = n.noise(n.scale(info.outputs["Location"], 1.7), 1.0, 0.0, 0.5); col = n.mix(1.0, col, n.mix(n.ramp(light, 0.3, 0.7), (0.80, 0.80, 0.82, 1), (1.20, 1.20, 1.16, 1)), "MULTIPLY")
    whole = n.mix(each.outputs[0], n.mix(each.outputs[2], (1, 1, 1, 1), (1.24, 1.02, 0.92, 1)), (0.84, 1.03, 0.98, 1)); col = n.mix(1.0, n.mix(1.0, col, whole, "MULTIPLY"), n.mix(n.math("ADD", 0.5, each.outputs[1]), (0.5, 0.5, 0.5, 1), (1.5, 1.5, 1.5, 1)), "MULTIPLY")
    col = n.mix(n.math("ADD", 0.02, n.math("MULTIPLY", one, 0.07)), col, (0.150, 0.152, 0.118, 1))          # dust and wax take the edge off the green
    face = n.mix(back, col, n.mix(0.55, col, n.mix(1.0, col, (1.9, 1.75, 2.3, 1), "MULTIPLY")))
    shine = n.math("ADD", rough - 0.10, n.math("MULTIPLY", one, 0.26)); n.put(b.inputs["Base Color"], face); n.put(b.inputs["Roughness"], n.math("ADD", shine, n.math("MULTIPLY", back, 0.30))); b.inputs["Specular IOR Level"].default_value = spec
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); n.put(tr.inputs[0], n.mix(1.0, col, (1.55, 1.62, 0.80, 1), "MULTIPLY")); mx = nt.nodes.new("ShaderNodeMixShader")
    n.put(mx.inputs[0], n.math("MULTIPLY", tint.outputs["Alpha"], through)); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def card_leaf(name):
    """Leaf for the card photographs: only its picture and its own colour. Dust, gloss and the differences between plants are added by the page."""
    m = bpy.data.materials.new("card_" + name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); from look import N
    n = N(nt); tint = nt.nodes.new("ShaderNodeAttribute"); tint.attribute_name = "tint"; uv = nt.nodes.new("ShaderNodeUVMap"); mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; n.put(mul.inputs[0], n.scale(n.image(trees.atlas(), uv.outputs[0], box=False), 2.0)); n.put(mul.inputs[1], tint.outputs[0])
    d, t, x, o = (nt.nodes.new("ShaderNode" + k) for k in ("BsdfDiffuse", "BsdfTranslucent", "MixShader", "OutputMaterial")); x.inputs[0].default_value = 0.3
    for q in (d, t): n.put(q.inputs[0], mul.outputs[0])
    nt.links.new(d.outputs[0], x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); return m


def stalk_material(name):
    """Green stems, palm sleeves and leaf ribs: plain colour with faint blotches."""
    m, nt, b, out = _new(name)
    if nt is None: return m
    from look import N
    n = N(nt); tint = nt.nodes.new("ShaderNodeAttribute"); tint.attribute_name = "tint"; pos = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    n.put(b.inputs["Base Color"], n.mix(1.0, tint.outputs[0], n.mix(n.noise(n.scale(pos, (6, 6, 1.5)), 2.0, 5.0, 0.6), (0.62, 0.62, 0.55, 1), (1.25, 1.2, 1.2, 1)), "MULTIPLY")); b.inputs["Roughness"].default_value = 0.5; b.inputs["Specular IOR Level"].default_value = 0.4
    return m


def core_material(name):
    """The dark twiggy inside of clipped shrubs."""
    m, nt, b, out = _new(name)
    if nt is None: return m
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "tint"; nt.links.new(a.outputs[0], d.inputs[0]); nt.links.new(d.outputs[0], out.inputs[0]); return m


def _small(path, size=1024, grey=False):
    """A lighter copy of a scan: bark is never seen close enough to need more."""
    out = os.path.join(trees.CACHE, "tex", os.path.basename(path).rsplit(".", 1)[0] + f"_{size}.jpg")
    if not os.path.exists(out):
        from PIL import Image
        os.makedirs(os.path.dirname(out), exist_ok=True); a = np.asarray(Image.open(path), np.float32); a = a / (65535 if a.max() > 255 else 255 if a.max() > 1 else 1); a = a[..., :3] if a.ndim == 3 else a
        if grey: a = a.mean(2) if a.ndim == 3 else a; a = (a - a.min()) / max(np.ptp(a), 1e-6)
        Image.fromarray((a * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS).save(out + ".jpg", quality=90); os.replace(out + ".jpg", out)
    return out


def bark_material(name, scan, color, keep=0.35, relief=0.02, strength=1.0, moss=0.35):
    m, nt, b, out = _new(name)
    if nt is None: return m
    from look import N, _mean
    n = N(nt); T = assets.texture(scan); T = dict(diff=_small(T["diff"]), disp=_small(T["disp"], grey=True)); uv = nt.nodes.new("ShaderNodeUVMap").outputs[0]; mean = _mean(T["diff"]); geo = nt.nodes.new("ShaderNodeNewGeometry"); pos = geo.outputs["Position"]
    unit = n.mix(1.0, n.image(T["diff"], uv, box=False), tuple(1 / max(c, 1e-3) for c in mean) + (1,), "MULTIPLY"); bw = nt.nodes.new("ShaderNodeRGBToBW"); n.put(bw.inputs[0], unit); g = nt.nodes.new("ShaderNodeCombineColor"); [n.put(g.inputs[i], bw.outputs[0]) for i in range(3)]
    tint = nt.nodes.new("ShaderNodeAttribute"); tint.attribute_name = "tint"
    col = n.mix(1.0, n.mix(1.0, tuple(trees.lin(color)) + (1,), n.mix(keep, g.outputs[0], unit), "MULTIPLY"), tint.outputs[0], "MULTIPLY")
    patch = n.noise(pos, 2.3, 5.0, 0.65); col = n.mix(n.math("MULTIPLY", n.ramp(patch, 0.52, 0.72), moss), col, (0.085, 0.10, 0.055, 1)); col = n.mix(n.math("MULTIPLY", n.ramp(n.noise(pos, 5.1, 4.0), 0.60, 0.68), 0.5 * moss), col, (0.33, 0.34, 0.30, 1))
    own = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]; z = nt.nodes.new("ShaderNodeSeparateXYZ"); n.put(z.inputs[0], own)
    col = n.mix(n.math("MULTIPLY", n.ramp(n.noise(n.scale(pos, (5.5, 5.5, 0.55)), 1.0, 4.0, 0.6), 0.50, 0.70), 0.55), col, n.mix(1.0, col, (0.38, 0.36, 0.34, 1), "MULTIPLY"))
    spot = n.math("MULTIPLY", n.ramp(n.noise(pos, 11.0, 2.0, 0.45), 0.60, 0.655), n.ramp(n.noise(pos, 1.3, 2.0), 0.42, 0.62)); col = n.mix(n.math("MULTIPLY", spot, min(1.0, 1.9 * moss)), col, (0.36, 0.375, 0.31, 1))
    foot = n.math("MULTIPLY", n.ramp(n.math("ADD", z.outputs[2], n.math("MULTIPLY", n.noise(pos, 7.0, 3.0), 0.5)), 0.30, 0.75, 1.0, 0.0), 0.55); col = n.mix(foot, col, (0.17, 0.135, 0.095, 1))
    n.put(b.inputs["Base Color"], col); b.inputs["Roughness"].default_value = 0.9; b.inputs["Specular IOR Level"].default_value = 0.25
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = strength; bump.inputs["Distance"].default_value = relief; n.put(bump.inputs["Height"], n.image(T["disp"], uv, False, False)); n.put(b.inputs["Normal"], bump.outputs[0])
    return m


MATERIAL = {
    "leaf_gloss": lambda: leaf_material("leaf_gloss", 0.36, 0.55, 0.38),
    "leaf_matt": lambda: leaf_material("leaf_matt", 0.6, 0.35, 0.45),
    "leaf_palm": lambda: leaf_material("leaf_palm", 0.40, 0.5, 0.35),
    "stalk": lambda: stalk_material("stalk"),
    "core": lambda: core_material("core"),
    "bark_grey": lambda: bark_material("bark_grey", "japanese_zelkova_bark", "#857a6b", 0.25, 0.006, 1.0, 0.5),
    "bark_palm": lambda: bark_material("bark_palm", "palm_tree_bark", "#a39c90", 0.4, 0.012, 1.0, 0.45),
    "bark_mango": lambda: bark_material("bark_mango", "bark_brown_02", "#574a3f", 0.3, 0.03),
}


# ------------------------------------------------------------------ hires
def _grown(kind, i):
    """Arrays of one variant and the list of boughs it carries, from the cache or freshly grown."""
    fn, opt = (KINDS.get(kind) or PARTS.get(kind) or GROUND[kind])[:2]; o = opt[i]
    key = hashlib.md5((inspect.getsource(fn) + repr(sorted(o.items(), key=str)) + str(CORE)).encode()).hexdigest()[:10]; path = os.path.join(trees.CACHE, f"{kind}.{i}.{key}.npz")
    if not os.path.exists(path):
        t = time.time(); G = fn(np.random.default_rng([sum(map(ord, kind)), i]), **o); G, at = G if isinstance(G, tuple) else (G, np.zeros((0, 8))); bad = [m for m, q in G.merged().items() if not all(np.isfinite(a).all() for a in q)]; assert not bad and np.isfinite(at).all(), f"{kind} {i}: not a number in {bad}"; os.makedirs(trees.CACHE, exist_ok=True); D = {"at": at}
        for m, (v, f, u, c) in G.merged().items(): D |= {f"{m}|v": v, f"{m}|f": f, f"{m}|u": u.astype(np.float32), f"{m}|c": (np.clip(trees._srgb(np.clip(c, 0, 1)), 0, 1) * 255 + 0.5).astype(np.uint8)}
        for f in os.listdir(trees.CACHE):          # older versions of the same variant
            if f.startswith(f"{kind}.{i}."): os.remove(os.path.join(trees.CACHE, f))
        tmp = path + f".{os.getpid()}.npz"; np.savez(tmp, **D); os.replace(tmp, path); print(f"grew {kind} {i}: {G.tris()} triangles, {len(at)} boughs in {time.time() - t:.1f} s", flush=True)
    z = np.load(path); return {m: [z[f"{m}|{a}"] for a in "vfuc"] for m in sorted({k.split("|")[0] for k in z.files if "|" in k})}, z["at"]


def mesh(name, parts, mats, normals=None):
    """One Blender mesh from arrays per material; everything is smooth shaded."""
    if name in bpy.data.meshes: return bpy.data.meshes[name]
    n = np.cumsum([0] + [len(p[0]) for p in parts.values()]); V, U, C = (np.concatenate([p[k] for p in parts.values()]) for k in (0, 2, 3)); F = np.concatenate([p[1] + o for p, o in zip(parts.values(), n)]).astype(np.int32)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.polygons.foreach_set("material_index", np.repeat(np.arange(len(parts)), [len(p[1]) for p in parts.values()]).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", U[F.ravel()].astype(np.float32).ravel()); a = me.attributes.new("tint", "BYTE_COLOR", "POINT"); a.data.foreach_set("color_srgb", (C.astype(np.float32) / 255).ravel()); me.update()
    for m in mats: me.materials.append(m)
    if normals is not None: me.normals_split_custom_set_from_vertices(normals)
    return me


def _model(kind, i):
    g, at = _grown(kind, i); return mesh(f"{kind}.{i}", g, [MATERIAL[m]() for m in g]), at


def hires(kind):
    """Variants of a plant, each a list of objects standing at the origin. None for a name that is not a plant."""
    if kind not in KINDS: return None
    out = []; put = bpy.context.scene.collection.objects.link
    if os.environ.get("NEU_COVER", "1") == "1" and _cover_now not in bpy.app.handlers.render_pre and "b_ground" in sys.modules: bpy.app.handlers.render_pre.append(_cover_now)
    if _own_crown not in bpy.app.handlers.render_pre: bpy.app.handlers.render_pre.append(_own_crown)
    for i in range(len(KINDS[kind][1])):
        me, at = _model(kind, i); o = bpy.data.objects.new(f"{kind}.{i}", me); put(o); g = [o]
        for k, x, y, z, yaw, tilt, s, flip in at:
            b = bpy.data.objects.new(f"{kind}.{i}.bough", _model(KINDS[kind][2], int(k))[0]); b.location = (x, y, z); b.rotation_euler = (0, tilt, yaw); b.scale = (s, -s if flip else s, s); put(b); g.append(b)
        out.append(g)
    return out


# ------------------------------------------------------------------ grass, weeds and litter near the camera
def _scan(key):
    """Meshes of a scanned small plant from Poly Haven, each with its foot at the origin."""
    name, want, _ = SCANS[key]; a, b = (want.split("%") + [""])[:2]; path = assets.model(name, "1k"); have = [m for m in bpy.data.meshes if m.get("scan") == key]
    if have: return have
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = [o for o in src.objects if o.endswith(b or a) and (not b or a in o)]
    out = []
    for o in dst.objects:
        if o is None or o.type != "MESH": continue
        o.data["scan"] = key; o.data.use_fake_user = True; out.append(o.data); bpy.data.objects.remove(o)
    return out


def _view(camera):
    """Eye, direction and half angle on plan from a camera object or from the numbers of shot.py's --cam."""
    if hasattr(camera, "matrix_world"):
        bpy.context.view_layer.update(); m = camera.matrix_world; d = m.to_quaternion() @ __import__("mathutils").Vector((0, 0, -1)); return m.translation.x, -m.translation.y, m.translation.z, d.x, -d.y, camera.data.angle / 2
    x, y, z, tx, ty, tz, fov = camera[:7]; return x, z, y, tx - x, tz - z, math.radians(fov) / 2


def slow(P, size, seed):
    """Smooth random field over the ground, about -1 to 1, with features of `size` metres. The same everywhere for every camera."""
    r = np.random.default_rng(seed); a = r.random(7) * 2 * math.pi; k = 2 * math.pi / size * r.uniform(0.35, 1.0, 7); return np.sin((P @ np.array([np.cos(a), np.sin(a)])) * k + r.random(7) * 6.28).sum(1) / 2.6


def _crowns():
    """Every tree of the scene, from whichever module: place, crown radius and kind."""
    out = []
    for o in bpy.context.scene.objects:
        k = o.name.split(".")[0]
        if o.instance_collection and k in SIZE and SIZE[k][2]: out.append((o.location.x, -o.location.y, SIZE[k][0] / 2 * o.scale.x, k))
    return out


def cover(outlines, camera, reach=60.0, seed=0, amount=1.0):
    """Grass, weeds, dry leaves and litter as instances on the soft ground in front of the camera, thinner with distance.
    `outlines` as from b_ground.outlines(), `camera` a camera object or (x, y, z, tx, ty, tz, fov). Returns the number placed."""
    import shapely
    from shapely.geometry import Polygon
    try: from b_ground import level
    except ImportError: from site_plan import ground; level = np.vectorize(ground)
    ex, ez, ey, dx, dz, half = _view(camera); a0 = math.atan2(dz, dx); rng = np.random.default_rng(seed + 77); wall = _walls(); old = bpy.data.collections.get("cover")
    if old: [bpy.data.objects.remove(o) for o in list(old.objects)]; bpy.data.collections.remove(old)
    C = bpy.data.collections.new("cover"); C["camera"] = getattr(camera, "name", ""); bpy.context.scene.collection.children.link(C); models, made = {}, 0
    if math.hypot(dx, dz) < 1e-6: half = math.pi
    hill = sys.modules.get("terrain"); lift = (lambda x, z: hill.ground(x, z)) if hill else (lambda x, z: 0 * np.asarray(x, float)); ey -= float(level(ex, ez)) + float(np.ravel(lift(np.array([ex]), np.array([ez])))[0])      # height above the ground from here on
    def cone(r): t = np.linspace(-min(math.pi, half + 0.12), min(math.pi, half + 0.12), 40) + a0; back = 1.5; return Polygon([(ex - math.cos(a0) * back, ez - math.sin(a0) * back)] + [(ex + r * math.cos(q), ez + r * math.sin(q)) for q in t]).buffer(1.0)
    def model(k):
        if k not in models: models[k] = _scan(k) if k in SCANS else [_model(k, i)[0] for i in range(len((GROUND.get(k) or KINDS[k])[1]))]
        return models[k]
    def strew(kind, area, per, near, far, s, spread=0.2, flat=0.0, thirst=0.36, worn=1.0):
        nonlocal made
        shape = area.intersection(cone(far)).difference(wall)
        if near > 0: shape = shape.difference(shapely.Point(ex, ez).buffer(near))
        if shape.is_empty or shape.area < 0.05: return
        n = shape.area * per * amount; x0, z0, x1, z1 = shape.bounds
        if kind.startswith("turf"): g = 1 / math.sqrt(per * amount); a, b = np.meshgrid(np.arange(x0, x1 + g, g), np.arange(z0, z1 + g, g)); P = np.stack([a.ravel(), b.ravel()], 1); P += rng.uniform(-0.42, 0.42, P.shape) * g          # a shaken grid leaves no holes in the turf
        else: P = rng.uniform((x0, z0), (x1, z1), (int(n * (x1 - x0) * (z1 - z0) / shape.area) + 4, 2))
        P = P[shapely.contains_xy(shape, P[:, 0], P[:, 1])]
        if kind.startswith("turf") and len(P):          # worn spots stay bare, dry patches and lush ones have their own mats
            P = P[slow(P, 4.5, 5) * 0.7 + slow(P, 1.1, 6) * 0.5 < rng.uniform(0.85, 1.35, len(P)) / worn]
        if kind == "joint" and len(P): P = P[slow(P, 9.0, 21) * 0.8 + slow(P, 1.6, 22) * 0.5 > 0.45 + rng.random(len(P)) * 0.7]
        if not len(P): return
        Y = np.asarray(level(P[:, 0], P[:, 1])) + lift(P[:, 0], P[:, 1]); M = model(kind); T = rng.uniform(-math.pi, math.pi, len(P)); Z = s * rng.uniform(1 - spread, 1 + spread, len(P)); W = rng.integers(0, len(M), len(P))
        if kind.startswith("turf"): dry = thirst + 0.30 * slow(P, 16.0, 1) + 0.24 * slow(P, 3.4, 2) + 0.12 * slow(P, 0.9, 3) + rng.normal(0, 0.10, len(P)); W = np.clip(dry * len(M), 0, (len(M) - 1) * worn).astype(int); Z = Z * (1 + 0.22 * slow(P, 2.6, 4)).clip(0.6, 1.5)
        for (x, z), y, t, q, w in zip(P, Y, T, Z, W): o = bpy.data.objects.new("c", M[w]); o.location = (x, -z, y); o.rotation_euler = (0, 0, t); o.scale = (q, q, q * (1 - flat)); C.objects.link(o)
        made += len(P)
    lawn, wild, field, bed = (outlines.get(k, Polygon()) for k in ("lawns", "wild", "field", "soil")); up = max(0.0, ey - 1.6); mid, end = min(14.0 + up, reach), reach
    if ey > 40: return 0
    bare = dry = Polygon()
    try: from b_ground import patches
    except ImportError: patches = lambda: []
    for g, m, *_ in patches():
        if m == "g_field_dry": dry = dry.union(g)
        elif m.startswith("g_dirt") or m in ("g_dust", "g_soil"): bare = bare.union(g)
    lawn, field, dry = lawn.difference(bare.buffer(-0.15)), field.difference(dry).difference(bare.buffer(-0.15)), field.intersection(dry)
    strew("turf", lawn, 5.4, 0, mid, 1.0); strew("turf_far", lawn, 1.7, mid, mid * 2.4, 1.1); strew("turf_far", lawn, 0.8, mid * 2.4, end, 1.35); strew("tuft", lawn, 0.015, 0, mid * 1.6, 0.42, 0.3); strew("tuft", shapely.union_all([lawn, field]).boundary.buffer(0.5).intersection(shapely.union_all([lawn, field])), 1.6, 0, mid * 1.5, 0.8, 0.45); strew("weed", lawn, 0.12, 0, mid, 1.0, 0.4); strew("fallen", lawn, 0.16, 0, mid * 1.6, 1.0, 0.3); strew("rubbish", lawn, 0.012, 0, mid, 1.0)
    strew("turf", field, 5.0, 0, mid, 1.0, thirst=0.22, worn=0.4); strew("turf_far", field, 1.7, mid, mid * 2.4, 1.1, thirst=0.22, worn=0.4); strew("turf_far", field, 0.8, mid * 2.4, end, 1.35, thirst=0.22, worn=0.4); strew("tuft", field, 0.010, 0, mid * 2, 0.45, 0.3); strew("fallen", field, 0.02, 0, mid, 1.0); strew("rubbish", field, 0.02, 0, mid, 1.0)
    strew("turf_dry", dry, 4.0, 0, mid, 1.05, 0.2); strew("turf_dry_far", dry, 1.5, mid, mid * 2.4, 1.05); strew("turf_dry_far", dry, 0.8, mid * 2.4, end, 1.3); strew("turf", dry, 1.0, 0, mid, 0.9)
    strew("tall", wild, 1.5, 0, mid * 1.3, 0.85, 0.35); strew("tall", wild, 0.6, mid * 1.3, end, 1.1, 0.35); strew("turf", wild, 2.0, 0, mid * 0.8, 1.5, 0.3); strew("weed", wild, 0.6, 0, mid, 1.7, 0.4); strew("fern", wild, 0.05, 0, mid * 1.5, 0.9, 0.3); strew("fallen", wild, 0.7, 0, mid, 1.1, 0.3); strew("rubbish", wild, 0.03, 0, mid, 1.2)
    strew("tuft", bed, 0.35, 0, mid * 2, 1.0, 0.4); strew("tall", bed, 0.10, 0, end, 0.7, 0.4); strew("weed", bed, 0.15, 0, mid, 1.2, 0.4); strew("fallen", bed, 0.10, 0, mid, 1.0); strew("rubbish", bed, 0.05, 0, mid, 1.2)
    hard = shapely.union_all([outlines.get(k, Polygon()) for k in ("roads", "walks", "yards", "lots")]); view = cone(mid * 1.8); under = [shapely.Point(x, z).buffer(r * 1.12) for x, z, r, k in _crowns() if not k.startswith("palm")]; under = shapely.union_all([g for g in under if g.intersects(view)] or [Polygon()])
    strew("fallen", under.intersection(shapely.union_all([lawn, wild, bed, field])), 0.85, 0, mid * 1.8, 0.85, 0.3); strew("fallen", under.intersection(hard), 0.13, 0, mid * 1.8, 0.75, 0.3)          # most leaves lie where they fell, paving gets swept
    strew("fallen", hard, 0.010, 0, mid * 1.4, 0.8, 0.3)      # blown on to the paving
    edge = shapely.union_all([lawn, wild, bed]).boundary.buffer(0.35).intersection(hard); strew("fallen", edge, 0.25, 0, mid * 1.6, 0.8, 0.3); strew("tuft", edge, 0.35, 0, mid * 1.6, 0.35, 0.4)      # gathered along the kerbs
    try:
        from b_ground import pieces
        lines = [g for j in pieces()[1] for g in (j if isinstance(j, (list, tuple)) else [j]) if hasattr(g, "buffer")]
    except (ImportError, IndexError): lines = []
    near = cone(mid * 1.5); lines = [g for g in lines if g.intersects(near)]
    if lines:          # only where dirt has gathered: along worn stretches, most joints stay clean
        seam = shapely.union_all(lines).intersection(near).buffer(0.022, cap_style=2).intersection(hard); strew("joint", seam, 34, 0, mid * 1.5, 1.0, 0.45)
    print("ground cover:", made, "pieces", flush=True); return made


def _own_crown(scene, *_):
    """Runs before every render: gives every tree its own hue, tone and share of brown, always the same for the same place."""
    for o in scene.objects:
        if o.instance_type == "COLLECTION" and "crown" not in o and o.name.split(".")[0] in SIZE:
            r = np.random.default_rng([int(abs(o.location.x) * 50), int(abs(o.location.y) * 50)]); o["crown"] = [float(r.random() ** 0.8), float(np.clip(r.normal(0.02, 0.17), -0.26, 0.28)), float(r.uniform(0.5, 1.0) if r.random() < 0.22 else r.uniform(0, 0.15))]; o.update_tag()


def _cover_now(scene, *_):
    """Runs before every render: strews the ground in front of the camera in use, once for each camera."""
    old = bpy.data.collections.get("cover")
    if scene.camera and not (old and old.get("camera") == scene.camera.name):
        import b_ground
        cover(b_ground.outlines(), scene.camera); bpy.context.view_layer.update()


# ------------------------------------------------------------------ web
# Light plants show photographs of small bunches, whole palm leaves and clipped surfaces of the detailed ones. The photographs
# are taken once in even light and kept as three sheets in blender/.assets/plants: python blender/b_plants.py photographs
def _tuft(**o): return lambda r: trees.bush(r, **{**dict(H=0.46, R=0.22, stems=7), **{k: v for k, v in o.items() if k not in ("H", "R", "stems")}})
def _sprig(col, leaf, lw=0.5, cell="gloss", mat="leaf_gloss"): return lambda r: trees.bush(r, H=0.17, R=0.08, stems=8, leaf=leaf, lw=lw, cell=cell, col=col, fresh=0.45, nodes=3, per=(6, 9), mat=mat, bare=0.2, stalk=0.03)
def _skin(per, **o): return lambda r: trees.clipped(r, **{**o, "kind": "hedge", "size": (1.0, 1.25), "n": int(per * 3.5), "shoots": 0, "stems": 0, "lift": 0, "thin": 0.2})
def _bunch(kind, i, r):
    def make(rng): trees.MINI = r; G = getattr(trees, kind)(rng, i); trees.MINI = None; return G
    e = trees.RISE[i // 3]; return make, (math.cos(e), 0, math.sin(e))


SIDE, OVER = (0, -1, 0.10), (0, -0.02, 1)
SHEETS = dict(
    trees=(512, 512, dict(mango_a=_bunch("mango_bough", 4, 0.62), mango_b=_bunch("mango_bough", 5, 0.62), mango_t=_bunch("mango_bough", 1, 0.62), narra_a=_bunch("narra_bough", 4, 0.72), narra_t=_bunch("narra_bough", 1, 0.72), mahogany_a=_bunch("mahogany_bough", 4, 0.62), mahogany_t=_bunch("mahogany_bough", 1, 0.62),
        rain_a=_bunch("rain_bough", 4, 1.05), rain_t=_bunch("rain_bough", 1, 1.05), small_a=_bunch("small_bough", 4, 0.36), small_t=_bunch("small_bough", 1, 0.36), airy_a=_bunch("airy_bough", 4, 0.66), talisay_a=(lambda r: trees.talisay_branch(r, 0, 1.05), (0.25, -1, 0.45)), talisay_p=(lambda r: trees.talisay_branch(r, 1), "plate"), mantaly_p=(lambda r: trees.mantaly_branch(r, 1), "plate"), mast=(trees.hanging, SIDE))),
    palms=(512, 1024, dict(royal=("palm_royal", 5), foxtail=("palm_foxtail", 3), coconut=("palm_coconut", 8), coconut_dry=("palm_coconut", -1), triangle=("palm_triangle", 7), clump=("palm_clump", 3), banana=("banana", 3), fan=("palm_fan", 0))),
    shrubs=(256, 256, dict(skin_green=(_skin(7600), "skin"), skin_broad=(_skin(4200, leaf=(0.042, 0.062), col=("#41672a", "#8fb03c"), fresh=0.28, bumps=0.05, fuzz=0.035), "skin"), skin_gold=(_skin(6500, **GOLD), "skin"), skin_red=(_skin(5600, **{k: v for k, v in BALL_RED.items() if k != "n"}), "skin"), skin_purple=(_skin(7300, **PURPLE), "skin"), skin_pale=(_skin(4200, col=("#8fa047", "#e4e6a8"), fresh=0.55, cell="small", mat="leaf_matt", core="#262b14", leaf=(0.032, 0.048)), "skin"), leaves=(None, "leaves"),
        sprig_green=(_sprig(("#35561f", "#7f9d35"), (0.026, 0.040)), SIDE), sprig_broad=(_sprig(("#41672a", "#8fb03c"), (0.042, 0.062)), SIDE), sprig_gold=(_sprig(("#8f9f2a", "#dcd24c"), (0.032, 0.05), mat="leaf_matt"), SIDE), sprig_red=(_sprig(("#a5482a", "#c46a35"), (0.034, 0.05), 0.36), SIDE), sprig_purple=(_sprig(("#3a1726", "#7a3550"), (0.03, 0.048), cell="small", mat="leaf_matt"), SIDE), sprig_pale=(_sprig(("#8fa047", "#e4e6a8"), (0.032, 0.048), cell="small", mat="leaf_matt"), SIDE),
        bush_green_a=(_tuft(), SIDE), bush_green_b=(_tuft(per=(9, 14)), SIDE), bush_santan_a=(_tuft(**SANTAN), SIDE), bush_santan_b=(_tuft(**SANTAN), SIDE), ti_plant_a=(lambda r: trees.bush(r, **{**TI, "H": 0.75, "R": 0.16, "stems": 3}), SIDE), bush_willow_a=(_tuft(**{**WILLOW, "nodes": 4}), SIDE), bush_lance_a=(_tuft(**{**WILLOW, "nodes": 4, "col": ("#33561f", "#6f9336"), "sag": 0.7}), SIDE), grass_clump_a=(lambda r: trees.tallgrass(r, H=0.62, R=0.22, n=120, col=("#5f8a2c", "#a6bd4c"), dry=0.06), SIDE), bush_gold_a=(_tuft(leaf=(0.045, 0.07), col=("#93a02c", "#d6cf4a"), fresh=0.5), SIDE), bush_pale_a=(_tuft(leaf=(0.06, 0.09), col=("#7e9a52", "#e2e4b0"), fresh=0.6, mat="leaf_matt", cell="broad"), SIDE), bush_wild_a=(_tuft(**WILD), SIDE), bush_wild_b=(_tuft(**{**WILD, "cell": "broad", "leaf": (0.10, 0.17), "lw": 0.55}), SIDE),
        cover_purple_a=(lambda r: trees.patch(r, W=0.42, D=0.3, n=34), SIDE), cover_gold_a=(lambda r: trees.patch(r, **{**COVER_GOLD, "W": 0.36, "D": 0.3, "n": 40}), SIDE), cover_green_a=(lambda r: trees.patch(r, **{**COVER_GREEN, "W": 0.42, "D": 0.3, "n": 34}), SIDE), rotunda_green_a=(lambda r: trees.patch(r, **{**COVER_GREEN, "H": 0.52, "W": 0.5, "D": 0.35, "n": 40, "leaf": (0.06, 0.10)}), SIDE), weeds_a=(lambda r: trees.weeds(r, 0.30, 0.5, 70), SIDE), weeds_b=(lambda r: trees.weeds(r, 0.30, 0.62, 70, broad=0.2), SIDE), bamboo_a=(trees.bamboo_tuft, SIDE), flowers_a=(_tuft(leaf=(0.035, 0.05), flowers=("#c2267e", 0.05, 0.9, 14)), SIDE),
        shrub_dark_a=(lambda r: trees.bush(r, **{**KINDS["shrub_dark"][1][0], "H": 0.55, "R": 0.42, "stems": 7}), SIDE), shrub_bright_a=(_tuft(leaf=(0.06, 0.10), col=("#4f8a26", "#9cc63e"), fresh=0.45), SIDE), shrub_lime_a=(_tuft(leaf=(0.06, 0.10), col=("#7c9a2c", "#c9d44c"), fresh=0.5), SIDE))),
)


def _photograph(only=()):
    """Takes every picture, or the ones named, and writes the sheets. Runs in its own Blender."""
    import shot
    from mathutils import Vector
    from PIL import Image
    from scipy import ndimage
    size = 2048; f = os.path.join(trees.CACHE, f"cards{CARDS}.json"); book = json.load(open(f)) if only else {}
    for sheet, (cw, ch, cells) in SHEETS.items():
        if only and not set(only) & set(cells): continue
        big = np.asarray(Image.open(os.path.join(trees.CACHE, f"cards{CARDS}_{sheet}.png")), np.float32) / 255 if only else np.zeros((size, size, 4), np.float32); gx = size // 256; used = np.zeros((gx, gx), bool)
        for name, (make, view) in cells.items():
            w, h = (512, 512) if view in ("skin", "leaves") else (cw, ch); i, j = w // 256, h // 256
            y, x = next((y, x) for y in range(gx - j + 1) for x in range(gx - i + 1) if not used[y : y + j, x : x + i].any()); used[y : y + j, x : x + i] = True
            if only and name not in only: continue
            bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; rng = np.random.default_rng(sum(map(ord, name))); x, y = x * 256, y * 256; rect = [(x + 2) / size, 1 - (y + h - 2) / size, (x + w - 2) / size, 1 - (y + 2) / size]
            if view == "leaves":
                a = np.asarray(Image.open(trees.atlas()).convert("RGB").resize((w, h), Image.LANCZOS), np.float32) / 255; big[y : y + h, x : x + w] = np.dstack([trees._srgb(np.clip(trees._lin(a) * 2 * 0.5, 0, 1)), np.ones((h, w))]); book[name] = dict(rect=[x / size, 1 - (y + h) / size, (x + w) / size, 1 - y / size], w=1, h=1); continue
            if sheet == "palms":
                trees.SHOTS = []; KINDS[make][0](np.random.default_rng(4), **KINDS[make][1][0]); a = trees.SHOTS[view if view >= 0 else len(trees.SHOTS) - 1] if trees.SHOTS else {}; trees.SHOTS = None; G = trees.Geo()
                if name == "fan": trees.fan_leaf(G, rng, np.array([0, -0.03, 0.0]), math.pi / 2, 0.30, 0.001, 0.60, trees.lin("#3f6a2c"), 0.25); W, H, c = 1.30, 2.60, np.array([0, 0.62, 0.0])
                else: trees.frond(G, rng, np.zeros(3), math.pi / 2, 0.0, bend=0.0, **{k: v for k, v in a.items() if k != "sag"}, sag=0.15); W, H, c = a["L"] / 2, a["L"], np.array([0, a["L"] / 2, 0]); 
                eye, up = Vector((0, 0, 1)), Vector((0, 1, 0))
                book[name] = dict(base=(trees.lin(a["col"]) if isinstance(a.get("col"), str) else np.asarray(a.get("col", trees.lin("#3f6a2c")))).tolist())
            else:
                G = make(rng); eye = Vector((0, -1, 0)) if view == "skin" else Vector((0, 0, 1)) if view == "plate" else Vector(view).normalized(); up = Vector((1, 0, 0)) if view == "plate" else (Vector((0, 0, 1)) - eye * eye.z).normalized(); P = np.concatenate([q[0] for m, q in G.merged().items()]); R = up.cross(eye); r_, u_ = P @ np.array(R), P @ np.array(up)
                if view == "skin": W = H = 0.84; c = np.array([0, 0, 0.62])
                elif view == "plate": L = {"talisay_p": 3.2, "mantaly_p": 1.4}[name]; W = H = L; c = np.array([L / 2, 0, 0])
                else: lo, hi = np.quantile(r_, (0.004, 0.996)), np.quantile(u_, (0.004, 0.996)); W = H = max(hi[1] - hi[0], lo[1] - lo[0]) * 1.03; c = np.array(R) * lo.mean() + np.array(up) * hi.mean()
                book[name] = {}
            parts = G.merged(); o = bpy.data.objects.new("o", mesh("o", parts={m: [v, f, u, (np.clip(trees._srgb(np.clip(q, 0, 1)), 0, 1) * 255 + 0.5).astype(np.uint8)] for m, (v, f, u, q) in parts.items()}, mats=[card_leaf(m) if m.startswith("leaf_") else MATERIAL[m]() for m in parts])); S.collection.objects.link(o)
            for m in bpy.data.materials:
                for n in m.node_tree.nodes if m.node_tree else ():
                    if n.type == "BSDF_PRINCIPLED": n.inputs["Specular IOR Level"].default_value = 0
            shot.engine(w, h, 14, int(os.environ.get("NEU_THREADS", 2))); C = S.cycles; C.max_bounces, C.diffuse_bounces, C.transmission_bounces, C.adaptive_threshold = 3, 2, 2, 0.1; S.render.use_persistent_data = False; S.view_settings.view_transform = "Standard"; S.view_settings.look = "None"; S.view_settings.exposure = 0.35; S.render.film_transparent = True; S.render.image_settings.color_mode = "RGBA"; W_ = bpy.data.worlds.new("w"); S.world = W_; W_.use_nodes = True; W_.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
            cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = max(W, H); right = up.cross(eye); from mathutils import Matrix
            cam.matrix_world = Matrix.Translation(Vector(c) + eye * 12) @ Matrix((right, up, eye)).transposed().to_4x4(); S.camera = cam; tmp = os.path.join(trees.CACHE, f"photo.{os.getpid()}.png"); S.render.filepath = tmp; bpy.ops.render.render(write_still=True); a = np.asarray(Image.open(tmp).convert("RGBA"), np.float32) / 255; os.remove(tmp)
            solid = a[..., 3] > 0.5; near = ndimage.distance_transform_edt(~solid, return_indices=True, return_distances=False); rgb = trees._lin(a[..., :3])[near[0], near[1]] * (1.9 if view == "skin" else 1.35); al = np.ones_like(a[..., 3]) if view == "skin" else a[..., 3]
            if view != "skin": al = al.copy(); al[:2] = al[-2:] = 0; al[:, :2] = al[:, -2:] = 0
            big[y : y + h, x : x + w] = np.dstack([trees._srgb(np.clip(rgb, 0, 1)), al]); book[name] |= dict(rect=rect, w=round(W, 3), h=round(H, 3)); print("photographed", name, round(W, 2), "m", flush=True)
        Image.fromarray((np.clip(big, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(trees.CACHE, f"cards{CARDS}_{sheet}.png"))
    json.dump(book, open(f, "w"))


def _owner(card):
    """The kind whose brightness decides the tone of a photograph."""
    if card.startswith(("skin_", "sprig_")): return {"green": "ball_green", "broad": "dome_green", "gold": "ball_gold", "red": "ball_red", "purple": "hedge_purple", "pale": "dome_pale"}[card.split("_")[1]]
    if card in SHEETS["palms"][2]: return "banana" if card == "banana" else "palm_" + card.split("_")[0]
    base = card.rsplit("_", 1)[0]; return {"flowers": "bougainvillea", "rain": "rain_tree", "small": "small_tree", "airy": "airy_tree", "mast": "mast_tree", "leaves": "croton"}.get(base, base)


# mean brightness of the detailed plants divided by that of the light ones, red, green and blue, measured under the render sky
TONE = {"airy_tree": (0.44, 0.47, 1.06), "ball_gold": (0.80, 0.83, 1.71), "ball_green": (0.95, 0.88, 3.59), "ball_red": (0.53, 1.01, 3.07), "bamboo": (0.44, 0.45, 0.96), "banana": (0.65, 0.55, 1.10),
        "bougainvillea": (0.53, 0.64, 1.05), "bush_gold": (0.47, 0.50, 1.64), "bush_green": (1.00, 0.84, 3.31), "bush_lance": (0.82, 0.70, 1.95), "bush_pale": (0.54, 0.57, 0.93), "bush_santan": (0.62, 0.92, 3.79),
        "bush_wild": (0.66, 0.61, 1.28), "bush_willow": (0.69, 0.58, 1.41), "cover_gold": (0.45, 0.47, 0.96), "cover_green": (0.53, 0.48, 1.15), "cover_purple": (0.47, 0.64, 0.71),
        "dome_green": (0.67, 0.72, 1.73), "dome_pale": (0.62, 0.66, 0.82), "grass_clump": (0.61, 0.75, 1.12), "hedge_purple": (0.87, 1.76, 1.59), "mahogany": (0.70, 0.65, 1.54), "mango": (0.95, 0.84, 2.13),
        "mantaly": (0.51, 0.56, 0.79), "mast_tree": (0.85, 0.72, 2.12), "narra": (0.79, 0.70, 1.89), "palm_clump": (0.45, 0.43, 0.78), "palm_coconut": (0.67, 0.59, 1.13), "palm_fan": (0.29, 0.56, 0.26),
        "palm_foxtail": (1.05, 1.01, 1.46), "palm_royal": (1.00, 0.86, 1.56), "palm_triangle": (0.74, 0.64, 1.03), "rain_tree": (0.71, 0.69, 1.76), "rotunda_green": (0.52, 0.47, 1.16),
        "shrub_bright": (0.45, 0.42, 1.40), "shrub_dark": (0.78, 0.67, 1.79), "shrub_lime": (0.38, 0.39, 1.30), "small_tree": (0.71, 0.68, 1.40), "talisay": (0.41, 0.38, 0.79), "ti_plant": (0.51, 0.97, 1.29), "weeds": (0.55, 0.55, 1.04)}


def cards():
    """The photographs' places and sizes. Takes them first if they are missing, then tones them so that light and detailed plants match."""
    from PIL import Image
    f = os.path.join(trees.CACHE, f"cards{CARDS}.json")
    ready = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards")
    if not CARDS and os.path.isdir(ready):          # photographs that were looked at and found right; without this folder they are taken again
        import shutil
        for sheet in SHEETS:
            png = os.path.join(trees.CACHE, f"cards_{sheet}.png"); source = os.path.join(ready, sheet + ".webp")
            if not os.path.exists(f) or not os.path.exists(png) or not np.array_equal(np.asarray(Image.open(png)), np.asarray(Image.open(source))): os.makedirs(trees.CACHE, exist_ok=True); Image.open(source).save(png); os.utime(png)
        shutil.copy(os.path.join(ready, "places.json"), f)
    if not os.path.exists(f): import subprocess; subprocess.run([sys.executable, os.path.abspath(__file__), "photographs"], check=True)
    B = json.load(open(f)); key = hashlib.md5((repr(sorted(TONE.items())) + inspect.getsource(cards)).encode()).hexdigest()[:8]
    for sheet, (_, _, cells) in SHEETS.items():
        src, out = os.path.join(trees.CACHE, f"cards{CARDS}_{sheet}.png"), os.path.join(trees.CACHE, f"toned{CARDS}_{sheet}.png"); mark = out + "." + key
        if os.path.exists(out) and os.path.exists(mark) and os.path.getmtime(mark) >= os.path.getmtime(src): continue
        a = np.asarray(Image.open(src).convert("RGBA"), np.float32) / 255; n = a.shape[0]; a = a.copy()
        for c in cells:
            u0, v0, u1, v1 = B[c]["rect"]; x0, x1, y0, y1 = (int(round(v)) for v in (u0 * n, u1 * n, (1 - v1) * n, (1 - v0) * n)); k = np.clip(TONE.get(_owner(c), (1, 1, 1)), 0.35, 2.2)
            if c == "mast":          # a few loose strings of leaves become one dense curtain: mirrored and shifted copies behind, darker with depth
                p = Image.fromarray((a[y0:y1, x0:x1] * 255).astype(np.uint8), "RGBA"); w, h = p.size; full = Image.new("RGBA", p.size)
                for dx, dy, turn, dim in ((-0.24, 0.05, 1, 0.42), (0.25, 0.02, 0, 0.42), (-0.12, -0.08, 0, 0.6), (0.13, 0.08, 1, 0.6), (-0.19, 0.12, 1, 0.8), (0.19, -0.05, 1, 0.8), (0, 0, 0, 1)):
                    q = p.transpose(Image.FLIP_LEFT_RIGHT) if turn else p; m = np.asarray(q, np.float32).copy(); m[..., :3] *= dim ** (1 / 2.2); layer = Image.new("RGBA", p.size); layer.paste(Image.fromarray(m.astype(np.uint8), "RGBA"), (int(dx * w), int(dy * h))); full.alpha_composite(layer)
                f_ = np.asarray(full, np.float32) / 255; f_ = f_.copy(); f_[..., 3][:3] = f_[..., 3][-3:] = 0; f_[..., 3][:, :3] = f_[..., 3][:, -3:] = 0; hole = f_[..., 3] < 0.02; f_[..., :3][hole] = a[y0:y1, x0:x1, :3][hole]; a[y0:y1, x0:x1] = f_
            if c != "leaves": a[y0:y1, x0:x1, :3] = np.clip(trees._srgb(trees._lin(a[y0:y1, x0:x1, :3]) * k), 0, 1)
        for q in os.listdir(trees.CACHE):
            if q.startswith(f"toned{CARDS}_{sheet}.png."): os.remove(os.path.join(trees.CACHE, q))
        Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").save(out); open(mark, "w").close()
    return B


def web_material(name):
    """Plain textured material that survives glTF: picture times COLOR_0, cut out at 0.42 for leaves."""
    from kit import lin
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "tint"; mix = nt.nodes.new("ShaderNodeMix"); mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"; mix.inputs["Factor"].default_value = 1; A = [q for q in mix.inputs if q.type == "RGBA"]
    path = os.path.join(trees.CACHE, f"toned{CARDS}_{name[5:]}.png") if name.startswith("LEAF_") else {"BARK_dark": lambda: _small(assets.texture("bark_brown_02")["diff"], 512), "BARK_grey": lambda: _small(assets.texture("japanese_zelkova_bark")["diff"], 512), "PALM_trunk": lambda: _small(assets.texture("palm_tree_bark")["diff"], 512)}.get(name, lambda: None)()
    if path: t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True); nt.links.new(t.outputs[0], A[0])
    else: A[0].default_value = (1, 1, 1, 1)
    nt.links.new(vc.outputs[0], A[1]); nt.links.new([q for q in mix.outputs if q.type == "RGBA"][0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85 if not name.startswith("LEAF_") else 0.7; b.inputs["Specular IOR Level"].default_value = 0.2; m.use_backface_culling = not name.startswith("LEAF_")
    if name.startswith("LEAF_"):
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.42; iv = nt.nodes.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1.0; nt.links.new(t.outputs["Alpha"], lt.inputs[0]); nt.links.new(lt.outputs[0], iv.inputs[1]); nt.links.new(iv.outputs[0], b.inputs["Alpha"])
    return m


def _light(kind, i, B):
    """Geo of the light version of one variant."""
    fn, opt, boughs = KINDS[kind]; o = opt[i]; rng = np.random.default_rng([sum(map(ord, kind)), i]); again = np.random.default_rng(i + 11); r = lambda *n: [B[k]["rect"] for k in n]; base = kind.split("_")[0]
    crowns = {"mango": (1.35, 1, ("mango_a", "mango_b"), ("mango_t",)), "rain": (2.2, 0.55, ("rain_a",), ("rain_t",)), "narra": (1.6, 1, ("narra_a",), ("narra_t",)), "mahogany": (1.3, 1, ("mahogany_a",), ("mahogany_t",)), "small": (0.68, 1, ("small_a",), ("small_t",)), "airy": (1.15, 1, ("airy_a",), ("airy_a",))}
    if base in crowns and boughs:
        r0, flat, side, top = crowns[base]; G, at = fn(rng, **o); H = at[:, 3].max(); card = B[side[0]]["w"] * (1.25 if kind.startswith("mango_big") else 1.12); most = {"mango_big": 1000, "mango_big_high": 1000, "rain_tree": 900, "rain_tree_dry": 620, "narra_dry": 560, "mango_young": 480, "small_tree": 420, "small_tree_high": 420, "airy_tree": 480, "narra_young": 520, "mahogany_young": 480}.get(kind, 820)
        return trees.light_crown(again, G, at, r0, flat, H, (r(*side), r(*top), r(*side)), card, most)
    if base in ("talisay", "mantaly"): G, at = fn(rng, **o); return trees.light_tiers(again, G, at, o.get("r0", 3.2) if base == "talisay" else 1.4, B[base + "_p"]["rect"], r("talisay_a"), B["talisay_a"]["w"] * (0.95 if kind == "talisay" else 1.25), {"talisay": 11, "talisay_big": 18}.get(kind, 0), base != "talisay")
    if kind.startswith("mast"):
        H, R = o.get("H", 7.0), o.get("R", 0.62); G = trees.Geo(); pos, _ = trees.stem(rng, H * 0.985, 0.02, 0.8, 0.03); G.tube("bark_grey", pos, np.linspace(o.get("trunk", 0.075) * 1.2, 0.008, len(pos)), 9, tile=0.5); return trees.light_column(again, G, H, R, r("mast"), int(np.clip(400 * R * H / 2.85, 200, 440)), 0.50 if H > 4 else 0.40)
    if kind.startswith("palm") or kind == "banana":
        n = "banana" if kind == "banana" else kind.split("_")[1]; f = n if n != "fan" else "royal"; u0, v0, u1, v1 = B["fan"]["rect"]; trees.PIC = dict(frond=B[f]["rect"], base=np.array(B[n]["base"]), fan=(u0, (v0 + v1) / 2, u1, v1)) | (dict(dry=B["coconut_dry"]["rect"]) if n in ("coconut", "triangle", "banana") else {}); G = fn(rng, **o); return G
    if fn is trees.clipped:
        tag = {"ball_green": "green", "hedge_green": "green", "hedge_low": "green", "dome_green": "broad", "dome_pale": "pale", "dome_gold": "gold"}.get(kind, base if base not in ("ball", "hedge") else kind.split("_")[1]); size = o.get("size", (0.5, 0.5, 0.46)); hedge = o.get("kind") == "hedge"
        return trees.light_skin(again, "hedge" if hedge else "ball", size, B["skin_" + tag]["rect"], r("sprig_" + tag), 0.85 if hedge else 1.0, o.get("lift", 0.0), o.get("stems", 0), 36 if hedge else 120 if size[0] < 0.7 else 180, B["sprig_" + tag]["w"] * (0.80 if hedge else 0.52 if size[0] < 0.7 else 0.8), 4 if not hedge else 2)
    if fn is trees.bush:
        H, R = o.get("H", 1.1), o.get("R", 0.6); n = [k for k in B if k.startswith(kind + "_")]; w = B[n[0]]["w"]; return trees.light_bush(again, H, R, r(*n), int(np.clip(46 * H * R / 0.6, 30, 80)), w)
    if fn is trees.patch: n = (kind if kind != "stage_weed" else "cover_green") + "_a"; W, D = o.get("W", 1.0), o.get("D", 0.6); return trees.light_bush(again, o.get("H", 0.30) * 1.05, D / 2, r(n), 42 if kind not in ("rotunda_green", "stage_weed") else 92 if kind != "stage_weed" else 9, B[n]["w"] * (0.5 if kind == "stage_weed" else 1) * (1 if kind != "rotunda_green" else 0.86), flat=True, aspect=W / D)
    if fn is trees.tallgrass: return trees.light_bush(again, 0.75, 0.75, r("grass_clump_a"), 34, B["grass_clump_a"]["w"])
    if fn is trees.weeds: return trees.light_bush(again, o.get("H", 0.65), o.get("R", 1.0), r("weeds_a", "weeds_b"), 60, B["weeds_a"]["w"] * 1.1, flat=True)
    if fn is trees.bougainvillea: return trees.light_bush(again, o.get("H", 2.2), o.get("R", 1.4) * 0.85, r("flowers_a"), 90, B["flowers_a"]["w"] * 1.1)
    if kind == "bamboo":
        G = fn(rng, **o); q = [np.concatenate(G.p["leaf_matt"][0])]; P = q[0].reshape(-1, 4, 3).mean(1); del G.p["leaf_matt"], G.n["leaf_matt"]; P = P[again.permutation(len(P))[:190]]; F = trees.unit(P * [1, 1, 0] + again.normal(0, 0.4, P.shape)); w = B["bamboo_a"]["w"] * 1.15; G.cards("LEAF_shrubs", P, F, np.repeat(trees.UP[None], len(P), 0), w, w, B["bamboo_a"]["rect"], np.ones(3), 0.15, 1, np.array([0, 0, 2.0]), 0.7); return G
    G = fn(rng, **o); return G          # crotons, dracaenas and agaves stay as leaves


def web(kind):
    """Light variants of a plant for the browser, each a list with one object that has UVs, bent normals and a colour per vertex."""
    if kind not in KINDS: return None
    B, out = cards(), []; code = hashlib.md5((inspect.getsource(trees) + inspect.getsource(_light) + json.dumps(B)).encode()).hexdigest()[:10]
    for i in range(1 if kind not in ("mango", "palm_royal", "bush_wild", "weeds", "small_tree") else 2):
        path = os.path.join(trees.CACHE, f"web.{kind}.{i}.{code}.npz")
        if not os.path.exists(path):
            trees.LIGHT = True
            try: G = _light(kind, i, B)
            finally: trees.LIGHT = False
            D = {}; u0, v0, u1, v1 = B["leaves"]["rect"]
            for m, (v, f, u, c) in G.merged().items():
                n = np.concatenate(G.n[m]); name = {"bark_mango": "BARK_dark", "bark_grey": "BARK_grey", "bark_palm": "PALM_trunk", "stalk": "PLANT_stalk", "core": "PLANT_stalk"}.get(m, m)
                if m.startswith("leaf_"): u = np.stack([u0 + u[:, 0] * (u1 - u0), v0 + u[:, 1] * (v1 - v0)], 1); c = np.clip(c * np.array([1.22, 1.30, 1.38, 1]), 0, 1); name = "LEAF_shrubs"
                if name in ("LEAF_trees", "LEAF_palms"): c = c * np.array([0.82, 0.82, 0.82, 1])
                if name.startswith("BARK") or name == "PALM_trunk": c = c * (np.array([0.62, 0.55, 0.48, 1]) if name == "BARK_dark" else 1)
                k = [name + "|" + a for a in "vfucn"]; old = D.get(k[1]); add = [v, f if old is None else f + len(D[k[0]]), u, c, n]
                for a, x in zip(k, add): D[a] = x if a not in D else np.concatenate([D[a], x])
            for f in os.listdir(trees.CACHE):
                if f.startswith(f"web.{kind}.{i}."): os.remove(os.path.join(trees.CACHE, f))
            np.savez(path, **D)
        z = np.load(path); names = sorted({k.split("|")[0] for k in z.files}); g = {m: [z[m + "|v"], z[m + "|f"], z[m + "|u"], (np.clip(trees._srgb(np.clip(z[m + "|c"], 0, 1)), 0, 1) * 255 + 0.5).astype(np.uint8)] for m in names}
        nor = np.concatenate([z[m + "|n"] for m in names]); me = mesh(f"web.{kind}.{i}", g, [web_material(m) for m in names], nor / np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-6)); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0
        o = bpy.data.objects.new(kind if i == 0 else f"{kind}.{i}", me); bpy.context.scene.collection.objects.link(o); out.append([o])
    return out


def for_web(instances):
    """The same planting with less undergrowth: a share of the small wild plants, each a little larger."""
    share = {"weeds": (0.21, 1.6), "bush_wild": (0.45, 1.2), "bush_green": (0.7, 1.1), "rotunda_green": (0.55, 1.3)}; out = {}
    for k, rows in instances.items():
        keep, grow = share.get(k, (1, 1)); out[k] = [[*r[:4], round(r[4] * grow, 3), *r[5:]] for i, r in enumerate(rows) if int((i + 1) * keep) > int(i * keep)]
    return out


# ------------------------------------------------------------------ placement
# crown width, height and height of the lowest leaves of each kind as modelled; a listed tree takes the size class nearest to its crown
SIZE = {"mango": (10.1, 9.9, 2.8), "mango_big": (15.3, 11.8, 3.6), "mango_young": (5.4, 6.4, 2.6), "mango_high": (8.6, 11.5, 4.2), "mango_big_high": (14.4, 13.9, 4.4), "narra_high": (8.1, 10.9, 4.3), "mahogany_high": (5.7, 10.5, 4.6), "narra": (11.8, 10.6, 3.1), "narra_young": (7.4, 7.6, 2.6), "mahogany": (8.7, 10.8, 3.3), "mahogany_young": (5.8, 7.5, 2.5), "rain_tree": (18.1, 11.7, 6.8), "talisay": (7.3, 7.6, 2.2), "talisay_big": (10.8, 11.8, 4.0),
        "small_tree": (3.5, 4.6, 1.6), "small_tree_high": (3.6, 6.1, 2.8), "airy_tree": (6.5, 8.0, 3.0), "mast_young": (0.95, 3.3, 0), "mast_tree": (1.25, 4.6, 0), "palm_royal": (5.7, 9.8, 4.3), "palm_royal_tall": (6.0, 14.4, 8.4), "rain_tree_dry": (18.1, 11.7, 6.8), "narra_dry": (11.8, 10.6, 3.1), "palm_foxtail": (3.7, 7.0, 2.8), "palm_foxtail_low": (3.6, 4.2, 0), "palm_coconut": (7.8, 10.3, 3.4), "palm_triangle": (4.2, 3.1, 1.3), "palm_fan": (2.8, 3.0, 0), "palm_clump": (3.4, 3.0, 0), "bamboo": (3.4, 7.0, 1.2), "banana": (3.0, 3.5, 0)}
HEADROOM = 3.05           # wanted under the lowest twig over walks, yards and roads; single leaves come 0.4 m lower
HIGH = {"mango_young": "mango_high", "mango": "mango_high", "mango_big": "mango_big_high", "narra_young": "narra_high", "narra": "narra_high", "mahogany_young": "mahogany_high", "mahogany": "mahogany_high", "small_tree": "small_tree_high"}
ORDER = {"mango": ("mango_young", "mango", "mango_big"), "narra": ("narra_young", "narra"), "mahogany": ("mahogany_young", "mahogany"), "talisay": ("talisay", "talisay_big")}
SOFT = ("lawns", "wild", "beds", "soil", "field")


def _sized(kind, w):
    k = min(ORDER.get(kind, (kind,)), key=lambda q: abs(math.log(w / SIZE[q][0]))); return k, min(1.45, max(0.55, w / SIZE[k][0]))


LOW_PARTS = dict(parking=3.0, long_shed=4.0, gate_w=4.0, gate_e=4.0, canopy=5.0, hall=5.0, porch=5.0, office=4.8, rear_house=5.0, annex=6.0, strip=4.0, apron=0.5, link=4.6, front=4.6)      # wall heights of the small parts of larger entries


def _walls(blocks=False):
    """Outlines of everything built, from the site plan. With `blocks` a list of (outline, height of the walls)."""
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    from site_plan import BUILDINGS
    out, high = [], []; now = [3.5]
    def rect(q): out.append(box(min(q[0], q[2]), min(q[1], q[3]), max(q[0], q[2]), max(q[1], q[3]))); high.append(now[0])
    def walk(d, base=3.5):
        mine = now[0] = d.get("eave", d.get("top", base))
        if "parts" in d: [walk(p, mine) for p in d["parts"].values()]; now[0] = mine
        if "walls" in d: rect(d["walls"])
        elif "roof" in d: rect(d["roof"])
        if "centre" in d and "length" in d:
            a = math.radians(d.get("heading", 90 - d.get("turn", 0) + 90)); L, W = d["length"] / 2, d["width"] / 2; f, s = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)]); c = np.array(d["centre"]); out.append(Polygon([c + f * i * L + s * j * W for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])); high.append(now[0])
        for k, v in d.items():
            if k in LOW_PARTS: now[0] = LOW_PARTS[k]
            elif k not in ("walls", "roof", "centre"): now[0] = mine
            if k in ("wings", "roofs"): [rect(q) for q in v]
            elif k in ("apron", "porch", "annex", "strip", "west", "north", "east", "link", "front", "south", "parking", "long_shed", "gate_w", "gate_e", "canopy", "hall", "office", "rear_house") and isinstance(v, tuple) and len(v) == 4 and not isinstance(v[0], tuple): rect(v)
    for b in BUILDINGS.values(): walk(b)
    return list(zip(out, high)) if blocks else unary_union(out)


class Site:
    """Where a trunk may stand: on soft ground if there is some within reach, never on a road or in a building."""

    def __init__(self):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.geometry import box
        self.free = unary_union([box(*q) if not isinstance(q[0], tuple) else Polygon(q) for q in FREE]); self.walls = _walls().buffer(0.7); self.clear = unary_union([Polygon(p) for p in plan().get("clear", ())])
        try:
            import b_ground
            o = b_ground.outlines(); self.names = {}
            for a in b_ground.areas(): self.names[a["n"]] = a["g"]
            self.soft = unary_union([o[k] for k in SOFT if k in o]).buffer(-0.12).difference(self.walls).difference(self.clear).difference(self.free); self.hard = unary_union([o[k] for k in ("roads", "lots") if k in o]).buffer(0.3).union(self.walls); self.paved = unary_union([o[k] for k in ("walks", "yards") if k in o]); self.under = unary_union([o[k] for k in ("roads", "lots", "walks", "yards") if k in o]); self.pits = unary_union([a["g"] for a in b_ground.areas() if a["c"] in ("road", "lot", "walk", "yard") and a["m"] != "soil"])
        except ImportError:
            self.names, self.soft, self.hard, self.paved, self.under, self.pits = {}, Polygon(), self.walls, Polygon(), Polygon(), Polygon()

    def stand(self, x, z, reach):
        from shapely.geometry import Point
        from shapely.ops import nearest_points
        p = Point(x, z)
        if self.soft.contains(p): return x, z
        if not self.soft.is_empty and self.soft.distance(p) <= (reach if self.hard.contains(p) else min(reach, 1.6)): q = nearest_points(self.soft, p)[0]; return q.x, q.y
        if not self.hard.contains(p): return x, z
        edge = nearest_points(self.hard.boundary, p)[0]; q = Point(edge.x + (edge.x - x) * 0.05, edge.y + (edge.y - z) * 0.05)
        return (q.x, q.y) if q.distance(p) <= reach and not self.hard.buffer(-0.01).contains(q) else None


def _clear(S, blocks, at, r, low):
    """Moves a tree away from walls until its crown (radius r, lowest boughs at `low`) no longer reaches into a building, by 4 m at most.
    Returns the place and the radius that fits there."""
    from shapely.geometry import Point
    from shapely.ops import nearest_points
    was = at; near = [g for g, h in blocks if h > max(3.0, low) and g.distance(Point(*at)) < r + 0.7]; room = lambda p: min([g.distance(Point(*p)) for g in near], default=99) - 0.7
    for _ in range(6):
        if room(at) >= r: break
        g = min(near, key=lambda g: g.distance(Point(*at))); q = nearest_points(g, Point(*at))[0]; d = max(g.distance(Point(*at)), 1e-3); k = r + 0.72 - d; to = (at[0] + (at[0] - q.x) / d * k, at[1] + (at[1] - q.y) / d * k)
        if math.dist(to, was) > 4.0 or S.free.contains(Point(*to)) or (S.hard.contains(Point(*to)) and not S.hard.contains(Point(*was))): break
        at = to
    return at, min(r, max(0.62 * r, room(at)))


def plan():
    with open(os.path.join(HERE, "plants.json")) as f: return json.load(f)


def _inside(rng, shape, n):
    """n random points in an outline, not too close to each other."""
    import shapely
    if shape.is_empty or n < 1: return np.zeros((0, 2))
    x0, y0, x1, y1 = shape.bounds; m = int(n * 6 * (x1 - x0) * (y1 - y0) / shape.area) + 20; P = rng.uniform((x0, y0), (x1, y1), (m, 2)); P = P[shapely.contains_xy(shape, P[:, 0], P[:, 1])]; gap = 0.62 * math.sqrt(shape.area / n); out = []; grid = {}
    for p in P:
        k = (int(p[0] // gap), int(p[1] // gap))
        if all((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 > gap * gap for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grid.get((k[0] + i, k[1] + j), ())): grid.setdefault(k, []).append(p); out.append(p)
        if len(out) >= n: break
    return np.array(out).reshape(-1, 2)


# nothing may be planted here: (x0, z0, x1, z1) or an outline. Stairs, doors and gates with the way up to them
FREE = [(-10.3, -1, 10.3, 21), (-8.4, 21, 8.4, 27), (-12.6, 9.4, -10.2, 11.4), (10.2, 9.4, 12.6, 11.4), (-174.4, 147, -155.7, 158), [(-183.9, 64.0), (-180.6, 64.5), (-183.7, 81.5), (-187.1, 81.0)], [(-201.5, 44.5), (-196.0, 45.5), (-197.5, 55.5), (-203.5, 54.5)], (-105, -26, -91, -18), (-104.6, 8, -92, 16), (76, 36, 86, 60),
        (-178.5, 177.5, -157.0, 187.0), (-171.0, 177.5, -157.6, 192), (-166.4, 157.5, -157.6, 180), (-321, 160, -312, 190), (-262, 150.2, -240, 150.4)]
SOLID = {"ball_green": 0.42, "dome_green": 0.30, "dome_pale": 0.12, "palm_triangle": 0.30, "mantaly": 0.10, "palm_foxtail": 0.12, "swordplant": 0.2}


def build(K, D):
    import parts
    from shapely.geometry import Point, Polygon, box
    P, S = plan(), Site(); blocks = _walls(True); rng = np.random.default_rng(1975); lost = []; gone = np.array(P.get("gone") or [[1e6, 1e6]]); import traffic; from shapely import LineString, prepare, union_all
    lanes = union_all([LineString(r["p"]).buffer(1.7) for r in traffic.routes().values()]); prepare(lanes)          # a car is 0.9 m wide to each side of its line
    free = lambda x, z: S.free.contains(Point(x, z)) or lanes.contains(Point(x, z)) or ((gone - (x, z)) ** 2).sum(1).min() < 0.09      # `gone`: spots found to run into walls
    try: from b_ground import level
    except ImportError: from site_plan import ground as level
    turn = lambda: rng.uniform(-math.pi, math.pi)
    def trunk(x, z, r, h=2.4): y = level(x, z); parts.col(K, x - r, x + r, y, y + h, z - r, z + r)
    def pit(x, z, r, n=14):
        """Round kerbed hole in the paving with the tree's soil in it."""
        y = level(x, z); q = lambda r, i: (x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)); w = lambda p, h: (p[0], y + h, p[1])
        for i in range(n):
            a, b, c, d = q(r, i), q(r, i + 1), q(r - 0.10, i), q(r - 0.10, i + 1); m = (a[0] + b[0] - 2 * x, 0, a[1] + b[1] - 2 * z)
            K.poly("concrete", [w(a, -0.03), w(b, -0.03), w(b, 0.11), w(a, 0.11)], m); K.poly("concrete", [w(a, 0.11), w(b, 0.11), w(d, 0.11), w(c, 0.11)], (0, 1, 0)); K.poly("concrete", [w(c, 0.06), w(d, 0.06), w(d, 0.11), w(c, 0.11)], (-m[0], 0, -m[2]))
        K.poly("soil", [w(q(r - 0.10, i), 0.06) for i in range(n)], (0, 1, 0))
    K.group = "plants"
    for x0, z0, x1, z1 in P["troughs"]:          # low kerbed beds on paving
        y = level((x0 + x1) / 2, (z0 + z1) / 2); parts.ring(K, "concrete", x0, x1, z0, z1, y - 0.05, y + 0.13, 0.11); K.poly("soil", [(x0 + 0.11, y + 0.09, z0 + 0.11), (x1 - 0.11, y + 0.09, z0 + 0.11), (x1 - 0.11, y + 0.09, z1 - 0.11), (x0 + 0.11, y + 0.09, z1 - 0.11)], (0, 1, 0))
    for kind, x, z, w, sure in P["trees"]:
        k, s = _sized(kind, w * rng.uniform(0.97, 1.03)); a = turn()          # drawn for every plant, placed or not, so that nothing else moves
        if sure < 2: x -= 0.17 * 0.62 * SIZE[k][1] * s          # crowns lean east on the picture
        at = S.stand(x, z, max(3.4, 0.45 * w)) if sure < 2 else (x, z)
        if at is not None and SIZE[k][2]: r = SIZE[k][0] / 2 * s; at, fit = _clear(S, blocks, at, r, SIZE[k][2] * s); s *= fit / r
        if at is None or (free(*at) and sure < 3): lost.append((kind, round(x, 1), round(z, 1))); continue
        if SIZE[k][2] and sure < 4:
            near, r = S.under.distance(Point(*at)), SIZE[k][0] / 2 * s
            if k == "small_tree" and r - 0.5 < near < r + 0.1: s *= max(0.82, (near - 0.1) / r)       # small trees on a median keep to it
            elif near < r + 0.15:          # the crown reaches over paving: prune it up, more so where the road lies above the foot of the tree
                q = [(at[0] + f * r * math.cos(t), at[1] + f * r * math.sin(t)) for f in (0.4, 0.75, 1.0) for t in np.arange(0, 6.28, 0.52)]; need = HEADROOM + max([0.0] + [level(*p) - level(*at) for p in q if S.under.contains(Point(*p))])
                need = max([need] + [h + 0.4 for g, h in blocks if 2.5 < h < 5.5 and g.distance(Point(*at)) < r])          # and clear of low roofs beside it
                if SIZE[k][2] * s < need and k in HIGH: k = HIGH[k]; s = min(1.25, max(0.55, 2 * r / SIZE[k][0]))          # the same crown on a taller stem
                s = min(1.5, max(s, need / SIZE[k][2]))
        if S.pits.contains(Point(*at)) and k not in ("mast_young", "palm_royal"): pit(*at, 1.15 if k.startswith(("mango_big", "talisay_big", "rain")) else 0.8 if SIZE[k][0] > 8 else 0.55)
        D.put(k, *at, a, s); trunk(*at, 0.15 if not k.startswith(("mango_big", "rain")) else 0.3)
    for kind, x, z, a, s, *up in P["singles"]:
        if free(x, z) and not up: lost.append((kind, x, z)); continue
        D.put(kind, x, z, math.radians(a), s, level(x, z) + up[0] if up and up[0] else None)
        if kind in SOLID: trunk(x, z, SOLID[kind] * s, 1.6)
    for kind, x0, z0, x1, z1, step, s, scatter in P["rows"]:
        L = math.hypot(x1 - x0, z1 - z0); n = max(1, round(L / (step * s))); a = math.atan2(-(z1 - z0), x1 - x0); last = None
        for i in range(n):
            t = (i + 0.5) / n; x, z = x0 + (x1 - x0) * t + rng.normal(0, scatter), z0 + (z1 - z0) * t + rng.normal(0, scatter)
            b, q = a + (math.pi if rng.random() < 0.5 else 0), s * rng.uniform(0.95, 1.06)
            if not free(x, z): D.put(kind, x, z, b, q); trunk(x, z, 0.24 * s, 1.0); w = 0.16 * s
            else: last = None; continue
            if last and 0.3 < math.hypot(x - last[0], z - last[1]) - 0.48 * s < 0.62: parts.col(K, min(x, last[0]) - w, max(x, last[0]) + w, min(level(x, z), level(*last)), level(x, z) + 1.0, min(z, last[1]) - w, max(z, last[1]) + w)          # too narrow to walk through, wide enough to get caught
            last = (x, z)
    for kind, area, per, s, spread in P["beds"]:
        shape = (S.names.get(area) if isinstance(area, str) else Polygon(area)) or Point(-0.4, 41.9).buffer(7.33)
        if area == "rotunda": shape = Point(-0.4, 41.9).buffer(6.85)       # half a patch inside the ring wall
        for x, z in _inside(rng, shape.difference(S.free), int(shape.area * per)):
            a, q = turn(), s * rng.uniform(1 - spread, 1 + spread)
            if not free(x, z): D.put(kind, x, z, a, q)
    wild = S.names and __import__("shapely").union_all([S.soft.intersection(g) for n, g in S.names.items() if n in ("mid road bank", "rear bank", "garden", "west bank", "west garden", "field trees", "dorm strip", "psb palms")])
    for kind, per, s, spread in P["wild"] if wild else ():
        for x, z in _inside(rng, wild, int(wild.area * per)):
            a, q = turn(), s * rng.uniform(1 - spread, 1 + spread)
            if not free(x, z): D.put(kind, x, z, a, q)
    rng = np.random.default_rng(79)
    for t in np.arange(-5.0, 5.0, 0.16):
        thick = 0.5 + 0.5 * math.sin(t * 1.9 + 0.6) + 0.35 * math.sin(t * 4.7)
        if rng.random() < 0.30 + 0.65 * thick: r = 10.6 + 0.26 + rng.uniform(-0.05, 0.16) + 0.10 * max(0, thick); D.put("stage_weed", -55.55 + math.sqrt(r * r - t * t), -22.35 + t, turn(), rng.uniform(0.6, 1.0) * (0.75 + 0.45 * max(0, thick)), -1.25)
    if lost: print(len(lost), "plants left out, they would stand in a way or in a wall:", lost)


if __name__ == "__main__" and sys.argv[1:2] == ["photographs"]:
    _photograph(sys.argv[2:])
