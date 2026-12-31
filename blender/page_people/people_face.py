"""Heads of the students: shape, skin, eyes, lashes, brows and what a face does while its owner walks or talks.

MakeHuman's head is refined once (four faces for one) and gets the forms it lacks: lid creases, philtrum, lip edges, folds. Its skin is painted
in texture space from positions on the head, so every person has their own freckles, moles and redness, and the page uses the same pictures.
Lengths in the painting are millimetres from the middle between the eyes, scaled to a head of common size.
"""
import hashlib
import json
import math
import os

import numpy as np
import scipy.sparse as sp
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from people_body import DIR, V, base, catmull, faces_v3, n_, rot, ss
from people_cloth import njit, nearest_on, vnormals
from people_look import CUTS, STYLES, clear_face, cut_m, guides_f, hair_f, knot, part_line, shade_m, Scalp
from numba import prange          # people_cloth has made sure that numba is there

CODE = hashlib.sha1(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:8]
lin = lambda h: np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))])
srgb = lambda c: np.where(np.clip(c, 0, 1) <= .0031308, np.clip(c, 0, 1) * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)

# Twenty-four invented heads: free mixtures of MakeHuman's morphs, chosen by eye so that no two look like relatives. Nobody in a photograph was used as a model.
# race: shares of asian, caucasian and african features; face: further morphs ("?" stands for both sides); smile: resting expression; tone: colour of the cheek in neutral light.
# lid: height of the crease in millimetres at the inner corner, middle and outer corner, and its depth; browform: millimetres from the middle between the eyes. Everything else is explained where it is used.
FACES = {
    "f1": dict(race=(.60, .26, .14), tone="#b98c6b", hair="long", makeup=.18, browfull=1.2, browlong=1.08, melanin=.90, redness=.40, iris="#4a2a17", lid=dict(inner=1.6, mid=3.2, outer=3.6, deep=.75), browform=dict(y=16.8, lift=2.4, arch=2.3), moles=3, spots=2, gaze=(2, 1),
               smile={"mouth-corner-puller": .38, "mouth-compression": .14, "mouth-retraction": .16, "eye-left-slit": .14, "eye-right-slit": .18},
               face={"head/head-oval": .70, "head/head-scale-vert-more": .16, "head/head-scale-horiz-less": .22, "cheek/?-cheek-volume-deflate": .12, "cheek/?-cheek-bones-out": .20, "chin/chin-width-min": .32, "chin/chin-prominent-more": .10, "eyes/?-eye-size-big": .16, "eyes/?-eye-corner2-up": .18, "eyebrows/eyebrows-trans-vert-more": .15, "nose/nose-scale-horiz-decr": .42, "nose/nose-scale-vert-decr": .12, "nose/nose-point-up": .15, "nose/nose-hump-lesshump": .3, "nose/nose-width3-min": .25, "mouth/mouth-lowerlip-volume-deflate": .10, "mouth/mouth-upperlip-volume-deflate": .15, "mouth/mouth-scale-vert-decr": .20, "mouth/mouth-scale-horiz-decr": .10, "mouth/mouth-angles-up": .20, "forehead/forehead-scale-vert-less": .30, "asym/asym-mouth-1-l": .12, "asym/asym-eye-2-r": .15, "asym/asym-jaw-1-l": .10}),
    "m1": dict(race=(.54, .28, .18), tone="#b08260", hair="crop", melanin=.92, redness=.35, iris="#43260f", lid=dict(inner=1.0, mid=2.2, outer=3.0, deep=.5), browform=dict(y=14.6, lift=1.0, arch=1.9, wide=1.0), beard=.35, moles=3, spots=5, gaze=(-2, 0),
               smile={"mouth-corner-puller": .32, "mouth-compression": .20, "mouth-retraction": .16, "eye-left-slit": .16, "eye-right-slit": .12},
               face={"head/head-oval": .20, "chin/chin-jaw-drop-less": .10, "chin/chin-width-max": .15, "chin/chin-prominent-more": .28, "chin/chin-bones-out": .15, "cheek/?-cheek-bones-out": .25, "cheek/?-cheek-volume-deflate": .22, "eyes/?-eye-size-big": .10, "nose/nose-hump-lesshump": .2, "nose/nose-width1-min": .25, "nose/nose-scale-horiz-decr": .25, "nose/nose-scale-vert-decr": .10, "mouth/mouth-angles-up": .15, "mouth/mouth-lowerlip-volume-inflate": .12, "head/head-age-less": .10, "neck/neck-scale-horiz-more": .12, "asym/asym-nose-1-l": .12, "asym/asym-mouth-2-r": .15, "asym/asym-jaw-2-r": .12}),
    "f2": dict(race=(.46, .12, .42), tone="#a37655", hair="shoulder", makeup=.15, melanin=.92, redness=.35, iris="#3b2110", lid=dict(inner=1.4, mid=2.8, outer=3.0, deep=.9), browform=dict(y=16.0, lift=1.6, arch=1.6, wide=.95), moles=5, spots=6, flush=1.1, part=.45,
               smile={"mouth-upward-retraction": 0.58, "mouth-corner-puller": .30, "mouth-retraction": .30, "eye-left-slit": .34, "eye-right-slit": .30},
               face={"head/head-round": .60, "head/head-fat": .20, "cheek/?-cheek-volume-inflate": .35, "chin/chin-width-max": .10, "chin/chin-height-min": .20, "eyes/?-eye-size-big": .10, "nose/nose-width2-max": .30, "nose/nose-width3-max": .25, "nose/nose-scale-vert-decr": .15, "nose/nose-volume-potato": .20, "mouth/mouth-scale-horiz-incr": .25, "mouth/mouth-lowerlip-volume-inflate": .30, "mouth/mouth-upperlip-volume-inflate": .25, "mouth/mouth-dimples-in": .5, "forehead/forehead-scale-vert-less": .15, "asym/asym-cheek-1-l": .2, "asym/asym-brown-1-r": .2}),
    "f3": dict(race=(.62, .36, .02), tone="#bf987c", hair="wavy", makeup=.45, melanin=.75, redness=.38, iris="#5a3419", lid=dict(inner=.8, mid=1.8, outer=3.4, deep=.45), browform=dict(y=16.6, lift=3.4, arch=1.6, wide=.85, outer=50.5), browcolour="#2c1d14", moles=2, spots=1, flush=.9, gaze=(-5, 1),
               smile={"mouth-corner-puller": .16, "mouth-compression": .20, "mouth-retraction": .06, "eye-left-slit": .20, "eye-right-slit": .22},
               face={"head/head-diamond": .45, "head/head-scale-vert-more": .30, "head/head-scale-horiz-less": .20, "cheek/?-cheek-bones-out": .45, "cheek/?-cheek-volume-deflate": .25, "chin/chin-width-min": .45, "chin/chin-prominent-more": .20, "chin/chin-height-max": .15, "eyes/?-eye-corner2-up": .55, "eyes/?-eye-epicanthus-in": .35, "eyes/?-eye-height2-min": .20, "nose/nose-scale-horiz-decr": .45, "nose/nose-scale-vert-incr": .15, "nose/nose-greek-moregreek": .15, "mouth/mouth-scale-horiz-decr": .10, "mouth/mouth-lowerlip-volume-inflate": .20, "mouth/mouth-cupidsbow-incr": .4, "asym/asym-eye-5-l": .2, "asym/asym-mouth-1-r": .2}),
    "f4": dict(race=(.88, .08, .04), tone="#ba9272", hair="bob", makeup=.30, melanin=.94, redness=.25, iris="#3f2411", lid=dict(inner=1.0, mid=2.2, outer=2.6, deep=.55), browform=dict(y=17.4, lift=.6, arch=.8, wide=.95, inner=12.5, outer=49), moles=1, spots=3, flush=1.2,
               smile={"mouth-corner-puller": .12, "mouth-compression": .10, "mouth-protusion": .06},
               face={"head/head-round": .45, "head/head-oval": .15, "cheek/?-cheek-bones-out": .15, "chin/chin-width-min": .22, "chin/chin-height-min": .08, "chin/chin-triangle": .20, "eyes/?-eye-size-big": .22, "eyes/?-eye-height2-max": .10, "eyes/?-eye-epicanthus-in": .30, "nose/nose-scale-vert-decr": .18, "nose/nose-point-up": .25, "nose/nose-width1-max": .15, "nose/nose-scale-horiz-decr": .20, "nose/nose-scale-depth-decr": .25, "mouth/mouth-scale-horiz-decr": .20, "mouth/mouth-lowerlip-volume-inflate": .30, "mouth/mouth-upperlip-volume-inflate": .15, "mouth/mouth-angles-up": .3, "asym/asym-jaw-1-r": .15, "asym/asym-eye-1-l": .15}),
    "f5": dict(race=(.38, .24, .38), tone="#a17354", hair="bangs", makeup=.25, melanin=.95, redness=.3, iris="#351d0e", lid=dict(inner=2.0, mid=4.0, outer=4.0, deep=1.0), browform=dict(y=15.6, lift=1.8, arch=2.8, wide=1.15), moles=4, spots=3, lipbrown=.28, part=.0,
               smile={"mouth-corner-puller": .22, "mouth-compression": .08, "mouth-retraction": .20, "eye-left-slit": .12, "eye-right-slit": .10},
               face={"head/head-square": .35, "head/head-rectangular": .15, "chin/chin-width-max": .30, "chin/chin-bones-out": .30, "chin/chin-prominent-more": .15, "cheek/?-cheek-bones-out": .20, "eyes/?-eye-size-big": .30, "eyes/?-eye-push1-in": .15, "nose/nose-width1-max": .20, "nose/nose-width3-max": .15, "nose/nose-hump-morehump": .15, "nose/nose-scale-vert-incr": .10, "mouth/mouth-scale-horiz-incr": .20, "mouth/mouth-lowerlip-volume-inflate": .50, "mouth/mouth-upperlip-volume-inflate": .50, "mouth/mouth-scale-vert-incr": .15, "asym/asym-nose-2-r": .15, "asym/asym-brown-2-l": .2}),
    "f6": dict(race=(.60, .10, .30), tone="#ae8262", hair="braid", makeup=.0, melanin=.93, redness=.35, iris="#442713", glasses=True, lid=dict(inner=1.2, mid=2.4, outer=2.6, deep=.7), browform=dict(y=15.4, lift=1.2, arch=1.0, wide=1.05), browodd=.9, moles=2, spots=16, freckles=.45, oil=1.2, part=.30,
               smile={"mouth-upward-retraction": 0.4, "mouth-corner-puller": .18, "mouth-retraction": .10, "eye-left-slit": .15, "eye-right-slit": .15},
               face={"head/head-invertedtriangular": .30, "head/head-scale-vert-more": .10, "cheek/?-cheek-bones-out": .20, "chin/chin-width-min": .25, "chin/chin-prominent-less": .15, "chin/chin-height-max": .10, "eyes/?-eye-move-in": .15, "eyes/?-eye-corner2-down": .30, "nose/nose-width3-max": .20, "nose/nose-scale-horiz-incr": .10, "nose/nose-point-down": .15, "mouth/mouth-trans-forward": .25, "mouth/mouth-upperlip-height-max": .15, "mouth/mouth-scale-horiz-incr": .05, "ears/?-ear-wing-out": .25, "asym/asym-mouth-2-l": .2, "asym/asym-ear-2-r": .3}),
    "f7": dict(race=(.44, .40, .16), tone="#ac8061", hair="waves", makeup=.40, melanin=.84, redness=.5, iris="#4d2c16", lid=dict(inner=2.2, mid=3.8, outer=4.4, deep=1.0), browform=dict(y=17.0, lift=2.6, arch=3.2, wide=1.0, peak=.68), moles=6, spots=1, liptint=.5, gaze=(6, 2),
               smile={"mouth-corner-puller": .34, "mouth-compression": .10, "mouth-retraction": .22, "eye-left-slit": .20, "eye-right-slit": .24},
               face={"head/head-diamond": .30, "head/head-rectangular": .25, "cheek/?-cheek-bones-out": .35, "cheek/?-cheek-inner-deflate": .25, "chin/chin-width-min": .10, "chin/chin-height-max": .20, "chin/chin-cleft-in": .15, "eyes/?-eye-size-big": .20, "eyes/?-eye-corner1-down": .20, "eyes/?-eye-move-out": .15, "nose/nose-scale-horiz-decr": .35, "nose/nose-scale-vert-incr": .20, "nose/nose-scale-depth-incr": .20, "nose/nose-curve-convex": .10, "mouth/mouth-scale-horiz-incr": .15, "mouth/mouth-lowerlip-volume-inflate": .30, "mouth/mouth-upperlip-volume-inflate": .15, "asym/asym-eye-3-r": .2, "asym/asym-cheek-2-l": .2}),
    "f8": dict(race=(.34, .14, .52), tone="#9c6d50", hair="pony", makeup=.0, melanin=.96, redness=.3, iris="#2f190c", lid=dict(inner=1.6, mid=3.0, outer=3.0, deep=.85), browform=dict(y=14.8, lift=2.4, arch=1.4, wide=.9, inner=11), moles=3, spots=5, oil=1.35, lipbrown=.32,
               smile={"mouth-corner-puller": .12, "mouth-compression": .16, "mouth-retraction": .22, "eye-left-slit": .10, "eye-right-slit": .10},
               face={"head/head-rectangular": .55, "head/head-scale-vert-more": .25, "chin/chin-width-max": .15, "chin/chin-height-max": .25, "chin/chin-prominent-more": .20, "chin/chin-jaw-drop-less": .15, "cheek/?-cheek-bones-out": .30, "cheek/?-cheek-volume-deflate": .35, "eyes/?-eye-size-small": .10, "eyes/?-eye-corner2-up": .15, "nose/nose-width2-max": .30, "nose/nose-width3-max": .35, "nose/nose-flaring-incr": .2, "nose/nose-point-width-more": .2, "mouth/mouth-scale-horiz-incr": .20, "mouth/mouth-lowerlip-volume-inflate": .25, "mouth/mouth-upperlip-volume-inflate": .40, "asym/asym-nose-3-l": .15, "asym/asym-jaw-3-r": .15}),
    "f9": dict(race=(.66, .26, .08), tone="#b58c6c", hair="teacher", makeup=.50, melanin=.80, redness=.45, grey=.10, iris="#43281a", white=.92, lid=dict(inner=1.4, mid=2.2, outer=2.0, deep=.9), browform=dict(y=16.4, lift=1.8, arch=2.6, wide=.70, outer=50), browcolour="#2e2018", wrinkles=.55, fold=1.7, moles=7, spots=3, eyeshade=1.1,
               smile={"mouth-corner-puller": .30, "mouth-compression": .16, "mouth-retraction": .16, "eye-left-slit": .22, "eye-right-slit": .22},
               face={"head/head-oval": .30, "head/head-fat": .15, "cheek/?-cheek-volume-inflate": .20, "cheek/?-cheek-trans-vert-down": .35, "chin/chin-width-max": .10, "neck/neck-double-more": .35, "eyes/?-eye-bag-max": .35, "eyes/?-eye-corner2-down": .20, "nose/nose-scale-horiz-incr": .10, "nose/nose-point-down": .15, "nose/nose-scale-vert-incr": .10, "mouth/mouth-laugh-lines-in": .4, "mouth/mouth-lowerlip-volume-deflate": .15, "mouth/mouth-upperlip-volume-deflate": .25, "asym/asym-eye-4-l": .25, "asym/asym-mouth-1-l": .2}),
    "f10": dict(race=(.92, .04, .04), tone="#bd977a", hair="bun", makeup=.15, melanin=.90, redness=.35, iris="#3a2010", lid=dict(inner=.4, mid=1.4, outer=2.0, deep=.25), browform=dict(y=17.2, lift=1.4, arch=1.0, wide=.9), moles=2, spots=8, flush=.8, part=.35,
               smile={"mouth-upward-retraction": 0.48, "mouth-corner-puller": .20, "mouth-retraction": .24, "eye-left-slit": .26, "eye-right-slit": .24},
               face={"head/head-round": .25, "head/head-square": .40, "head/head-scale-vert-more": .30, "head/head-fat": .20, "head/head-scale-horiz-more": .10, "chin/chin-prominent-more": .15, "cheek/?-cheek-volume-inflate": .10, "cheek/?-cheek-bones-out": .25, "eyes/?-eye-size-small": .15, "eyes/?-eye-epicanthus-in": .55, "eyes/?-eye-move-out": .20, "eyes/?-eye-height3-min": .15, "nose/nose-scale-depth-decr": .35, "nose/nose-scale-vert-decr": .20, "nose/nose-point-up": .20, "nose/nose-width1-max": .30, "mouth/mouth-scale-horiz-decr": .10, "mouth/mouth-lowerlip-volume-inflate": .10, "asym/asym-cheek-2-r": .2, "asym/asym-brown-1-l": .2}),
    "f11": dict(race=(.40, .08, .52), tone="#8f6248", hair="lowbun", makeup=.0, melanin=.88, redness=.35, grey=.16, iris="#2d180c", white=.88, lid=dict(inner=1.6, mid=2.0, outer=1.8, deep=1.1), browform=dict(y=15.6, lift=.4, arch=1.8, wide=.85), browfull=.7, wrinkles=.7, fold=2.0, moles=9, spots=6, eyeshade=1.4, oil=1.25, lipbrown=.34, part=.30,
                smile={"mouth-upward-retraction": 0.20, "mouth-corner-puller": .32, "mouth-retraction": .26, "eye-left-slit": .26, "eye-right-slit": .30},
                face={"head/head-round": .50, "head/head-fat": .55, "head/head-square": .25, "cheek/?-cheek-volume-inflate": .50, "cheek/?-cheek-trans-vert-down": .30, "neck/neck-double-more": .85, "neck/neck-scale-horiz-more": .30, "chin/chin-width-max": .25, "eyes/?-eye-bag-max": .45, "eyes/?-eye-size-small": .10, "nose/nose-width3-max": .50, "nose/nose-width2-max": .40, "nose/nose-volume-potato": .45, "nose/nose-flaring-incr": .25, "mouth/mouth-scale-horiz-incr": .25, "mouth/mouth-laugh-lines-in": .6, "asym/asym-mouth-2-r": .2, "asym/asym-jaw-2-l": .2}),
    "f12": dict(race=(.44, .32, .24), tone="#a87b5a", hair="lowtail", makeup=.10, melanin=.91, redness=.4, iris="#3b2110", lid=dict(inner=2.0, mid=3.4, outer=3.2, deep=1.2), browform=dict(y=15.0, lift=2.0, arch=1.8, wide=.75), wrinkles=.25, fold=1.4, moles=4, spots=5, eyeshade=1.2,
                smile={"mouth-corner-puller": .18, "mouth-compression": .14, "mouth-retraction": .10, "eye-left-slit": .10, "eye-right-slit": .14},
                face={"head/head-triangular": .20, "head/head-scale-horiz-less": .30, "head/head-scale-vert-more": .15, "cheek/?-cheek-volume-deflate": .55, "cheek/?-cheek-bones-out": .45, "chin/chin-prominent-more": .10, "chin/chin-width-min": .15, "eyes/?-eye-size-big": .15, "eyes/?-eye-push1-in": .30, "nose/nose-scale-depth-incr": .25, "nose/nose-hump-morehump": .35, "nose/nose-scale-vert-incr": .20, "nose/nose-point-width-more": .15, "mouth/mouth-scale-horiz-incr": .10, "mouth/mouth-upperlip-volume-deflate": .15, "mouth/mouth-trans-forward": .10, "asym/asym-nose-1-r": .25, "asym/asym-eye-6-l": .2}),
    "m2": dict(race=(.34, .12, .54), tone="#99694c", hair="side", melanin=.95, redness=.3, iris="#2f1a0c", lid=dict(inner=1.4, mid=2.4, outer=2.8, deep=.9), browform=dict(y=13.8, lift=.4, arch=1.2, wide=1.1), beard=.5, moles=4, spots=7, oil=1.2, lipbrown=.34, part=.40,
               smile={"mouth-upward-retraction": 0.54, "mouth-corner-puller": .26, "mouth-retraction": .34, "eye-left-slit": .32, "eye-right-slit": .30},
               face={"head/head-square": .50, "head/head-scale-horiz-more": .20, "chin/chin-width-max": .40, "chin/chin-bones-out": .25, "chin/chin-prominent-more": .10, "eyes/?-eye-size-small": .05, "eyebrows/eyebrows-trans-vert-less": .30, "nose/nose-width2-max": .40, "nose/nose-width3-max": .45, "nose/nose-flaring-incr": .30, "nose/nose-scale-vert-decr": .10, "mouth/mouth-scale-horiz-incr": .35, "mouth/mouth-lowerlip-volume-inflate": .40, "mouth/mouth-upperlip-volume-inflate": .40, "neck/neck-scale-horiz-more": .25, "asym/asym-nose-2-l": .2, "asym/asym-brown-2-r": .2}),
    "m3": dict(race=(.80, .19, .01), tone="#bc977a", hair="curtain", melanin=.86, redness=.45, iris="#4a2a15", lid=dict(inner=.4, mid=1.6, outer=2.8, deep=.35), browform=dict(y=15.4, lift=1.6, arch=1.0, wide=.85, outer=51), moles=3, spots=9, flush=1.2, beard=.15, gaze=(3, -2),
               smile={"mouth-corner-puller": .14, "mouth-compression": .12, "mouth-retraction": .06, "eye-left-slit": .18, "eye-right-slit": .14},
               face={"head/head-oval": .35, "head/head-scale-vert-more": .30, "head/head-scale-horiz-less": .35, "chin/chin-width-min": .35, "chin/chin-height-max": .15, "cheek/?-cheek-bones-out": .15, "cheek/?-cheek-volume-deflate": .40, "eyes/?-eye-corner2-up": .45, "eyes/?-eye-epicanthus-in": .45, "eyes/?-eye-height2-min": .15, "nose/nose-scale-horiz-decr": .40, "nose/nose-scale-vert-incr": .20, "nose/nose-scale-depth-incr": .10, "mouth/mouth-lowerlip-volume-inflate": .15, "mouth/mouth-scale-horiz-decr": .15, "neck/neck-scale-horiz-less": .30, "neck/neck-scale-vert-more": .25, "head/head-age-less": .15, "asym/asym-eye-7-r": .2, "asym/asym-mouth-1-r": .15}),
    "m4": dict(race=(.60, .12, .28), tone="#ab7e5f", hair="short", melanin=.93, redness=.35, iris="#3b2110", glasses=True, lid=dict(inner=1.0, mid=1.8, outer=2.0, deep=.7), browform=dict(y=14.6, lift=.4, arch=1.0, wide=.95), beard=.30, moles=2, spots=6, flush=1.4, oil=1.25,
               smile={"mouth-corner-puller": .30, "mouth-compression": .16, "mouth-retraction": .20, "eye-left-slit": .24, "eye-right-slit": .24},
               face={"head/head-round": .65, "head/head-fat": .50, "head/head-scale-horiz-more": .20, "cheek/?-cheek-volume-inflate": .50, "neck/neck-double-more": .70, "neck/neck-scale-horiz-more": .30, "chin/chin-width-max": .10, "chin/chin-height-min": .20, "eyes/?-eye-size-small": .20, "nose/nose-width2-max": .25, "nose/nose-volume-potato": .30, "nose/nose-point-up": .10, "mouth/mouth-scale-horiz-decr": .15, "mouth/mouth-lowerlip-volume-inflate": .30, "mouth/mouth-upperlip-volume-inflate": .10, "asym/asym-cheek-1-r": .25, "asym/asym-ear-1-l": .3}),
    "m5": dict(race=(.40, .52, .08), tone="#bd9373", hair="quiff", melanin=.86, redness=.45, iris="#573218", lid=dict(inner=1.6, mid=2.8, outer=2.4, deep=1.1), browform=dict(y=13.4, lift=.8, arch=1.6, wide=1.15), beard=.85, jawbeard=.8, moles=5, spots=2, gaze=(-4, 1),
               smile={"mouth-corner-puller": .20, "mouth-compression": .16, "mouth-retraction": .12, "eye-left-slit": .22, "eye-right-slit": .26},
               face={"head/head-rectangular": .40, "head/head-square": .15, "chin/chin-width-max": .25, "chin/chin-prominent-more": .40, "chin/chin-height-max": .20, "chin/chin-cleft-in": .35, "chin/chin-bones-out": .25, "cheek/?-cheek-bones-out": .25, "cheek/?-cheek-volume-deflate": .25, "eyes/?-eye-push1-in": .30, "eyebrows/eyebrows-trans-depth-more": .30, "eyebrows/eyebrows-trans-vert-less": .30, "nose/nose-scale-vert-incr": .25, "nose/nose-scale-depth-incr": .30, "nose/nose-hump-morehump": .15, "nose/nose-scale-horiz-decr": .25, "mouth/mouth-upperlip-volume-deflate": .15, "mouth/mouth-scale-horiz-incr": .10, "asym/asym-nose-4-r": .2, "asym/asym-jaw-1-l": .2}),
    "m6": dict(race=(.56, .08, .36), tone="#a27455", hair="mop", melanin=.93, redness=.35, iris="#38200f", lid=dict(inner=1.4, mid=2.8, outer=2.8, deep=.7), browform=dict(y=15.6, lift=1.0, arch=.9, wide=.85), browodd=.8, moles=2, spots=18, oil=1.3, beard=.45,
               smile={"mouth-corner-puller": .08, "mouth-compression": .12, "mouth-protusion": .05},
               face={"head/head-invertedtriangular": .15, "head/head-rectangular": .25, "head/head-scale-vert-more": .25, "chin/chin-height-max": .20, "chin/chin-bones-out": .20, "cheek/?-cheek-volume-deflate": .28, "cheek/?-cheek-bones-out": .20, "eyes/?-eye-size-big": .05, "eyes/?-eye-corner2-down": .15, "nose/nose-width1-max": .15, "nose/nose-scale-vert-decr": .15, "nose/nose-width3-max": .15, "mouth/mouth-trans-forward": .20, "mouth/mouth-upperlip-volume-inflate": .25, "ears/?-ear-wing-out": .55, "ears/?-ear-size-big": .30, "neck/neck-scale-horiz-less": .25, "asym/asym-ear-3-l": .3, "asym/asym-eye-8-l": .2}),
    "m7": dict(race=(.32, .30, .38), tone="#9d6f50", hair="curly", melanin=.92, redness=.45, iris="#3d2210", lid=dict(inner=2.0, mid=3.4, outer=3.0, deep=1.1), browform=dict(y=13.6, lift=1.4, arch=1.8, wide=1.25), browfull=1.2, beard=.95, jawbeard=.55, moles=4, spots=3, lipbrown=.28,
               smile={"mouth-corner-puller": .28, "mouth-compression": .06, "mouth-retraction": .26, "eye-left-slit": .16, "eye-right-slit": .20},
               face={"head/head-oval": .30, "head/head-rectangular": .20, "chin/chin-width-max": .10, "chin/chin-prominent-more": .20, "cheek/?-cheek-bones-out": .30, "cheek/?-cheek-inner-deflate": .30, "eyes/?-eye-size-big": .20, "eyes/?-eye-move-in": .15, "nose/nose-width2-max": .15, "nose/nose-scale-vert-incr": .15, "nose/nose-curve-convex": .25, "nose/nose-scale-depth-incr": .15, "nose/nose-point-down": .20, "mouth/mouth-scale-horiz-incr": .15, "mouth/mouth-lowerlip-volume-inflate": .45, "mouth/mouth-upperlip-volume-inflate": .30, "asym/asym-mouth-2-l": .2, "asym/asym-nose-1-l": .2}),
    "m8": dict(race=(.26, .14, .60), tone="#8a5c42", hair="buzz", melanin=.96, redness=.3, iris="#2a160a", lid=dict(inner=1.2, mid=2.0, outer=2.4, deep=.9), browform=dict(y=13.0, lift=1.0, arch=.8, wide=.9), beard=.6, moles=2, spots=4, oil=1.4, lipbrown=.38,
               smile={"mouth-corner-puller": .10, "mouth-compression": .14, "mouth-retraction": .20, "eye-left-slit": .16, "eye-right-slit": .12},
               face={"head/head-rectangular": .50, "head/head-scale-vert-more": .25, "chin/chin-height-max": .30, "chin/chin-prominent-more": .30, "chin/chin-jaw-drop-less": .20, "chin/chin-bones-out": .30, "cheek/?-cheek-bones-out": .35, "cheek/?-cheek-volume-deflate": .30, "eyebrows/eyebrows-trans-depth-more": .30, "eyes/?-eye-size-small": .15, "nose/nose-width3-max": .40, "nose/nose-width1-max": .15, "nose/nose-scale-vert-incr": .10, "nose/nose-flaring-incr": .2, "mouth/mouth-scale-horiz-incr": .25, "mouth/mouth-lowerlip-volume-inflate": .35, "mouth/mouth-upperlip-volume-inflate": .45, "neck/neck-scale-horiz-more": .35, "asym/asym-jaw-2-r": .2, "asym/asym-brown-1-l": .2}),
    "m9": dict(race=(.84, .06, .10), tone="#aa7b5b", hair="fringe", melanin=.93, redness=.35, iris="#38200f", lid=dict(inner=.2, mid=1.0, outer=2.2, deep=.2), browform=dict(y=14.8, lift=2.2, arch=.6, wide=.8, outer=51), moles=3, spots=6, beard=.25, oil=1.3, part=.35,
               smile={"mouth-upward-retraction": 0.48, "mouth-corner-puller": .30, "mouth-retraction": .28, "eye-left-slit": .30, "eye-right-slit": .30},
               face={"head/head-diamond": .55, "head/head-scale-horiz-more": .10, "chin/chin-width-min": .20, "chin/chin-prominent-more": .10, "cheek/?-cheek-bones-out": .60, "cheek/?-cheek-volume-deflate": .30, "eyes/?-eye-size-small": .20, "eyes/?-eye-corner2-up": .30, "eyes/?-eye-epicanthus-in": .60, "eyes/?-eye-move-out": .10, "nose/nose-scale-depth-decr": .30, "nose/nose-width2-max": .15, "nose/nose-scale-vert-decr": .10, "mouth/mouth-scale-horiz-incr": .10, "mouth/mouth-lowerlip-volume-inflate": .10, "neck/neck-scale-horiz-more": .15, "asym/asym-eye-2-l": .25, "asym/asym-cheek-2-r": .2}),
    "m10": dict(race=(.46, .24, .30), tone="#a27454", hair="slick", melanin=.94, redness=.35, iris="#36200f", lid=dict(inner=1.4, mid=2.2, outer=2.0, deep=1.0), browform=dict(y=13.2, lift=.2, arch=1.6, wide=1.2), browfull=1.15, beard=1.5, jawbeard=.45, wrinkles=.12, moles=5, spots=3, oil=1.3,
                smile={"mouth-corner-puller": .16, "mouth-compression": .12, "mouth-retraction": .14, "eye-left-slit": .20, "eye-right-slit": .22},
                face={"head/head-square": .45, "head/head-fat": .15, "chin/chin-width-max": .45, "chin/chin-bones-out": .35, "chin/chin-height-min": .15, "cheek/?-cheek-volume-inflate": .10, "eyebrows/eyebrows-trans-depth-more": .25, "eyebrows/eyebrows-angle-down": .20, "eyes/?-eye-size-small": .10, "nose/nose-scale-horiz-incr": .15, "nose/nose-width1-max": .20, "nose/nose-point-width-more": .30, "mouth/mouth-scale-horiz-incr": .10, "mouth/mouth-lowerlip-volume-inflate": .20, "neck/neck-scale-horiz-more": .45, "asym/asym-nose-3-r": .25, "asym/asym-jaw-3-l": .2}),
    "m11": dict(race=(.62, .28, .10), tone="#b78b6a", hair="grey", melanin=.88, redness=.25, grey=.58, thinning=.9, iris="#3f2614", white=.88, glasses=True, lid=dict(inner=1.2, mid=1.4, outer=1.2, deep=1.0), browform=dict(y=14.0, lift=.2, arch=1.8, wide=1.05), browfull=.8, browcolour="#3a302a", beard=.45, wrinkles=1.0, fold=2.2, moles=10, spots=4, eyeshade=1.3, flush=1.2,
                smile={"mouth-corner-puller": .22, "mouth-compression": .20, "mouth-retraction": .12, "eye-left-slit": .20, "eye-right-slit": .16},
                face={"head/head-oval": .20, "head/head-fat": .35, "head/head-rectangular": .15, "cheek/?-cheek-trans-vert-down": .45, "cheek/?-cheek-volume-inflate": .20, "neck/neck-double-more": .75, "chin/chin-width-max": .15, "eyes/?-eye-bag-max": .60, "eyes/?-eye-corner2-down": .35, "nose/nose-scale-vert-incr": .20, "nose/nose-volume-potato": .25, "nose/nose-point-down": .25, "ears/?-ear-size-big": .30, "ears/?-ear-lobe-max": .4, "mouth/mouth-laugh-lines-in": .6, "mouth/mouth-upperlip-volume-deflate": .30, "mouth/mouth-lowerlip-volume-deflate": .15, "asym/asym-mouth-1-l": .25, "asym/asym-eye-4-r": .25}),
    "m12": dict(race=(.40, .16, .44), tone="#8f6247", hair="guard", melanin=.93, redness=.35, iris="#2c180b", white=.90, lid=dict(inner=1.2, mid=1.8, outer=1.8, deep=1.0), browform=dict(y=13.4, lift=.4, arch=1.2, wide=1.1), beard=1.2, jawbeard=.5, moustache=.9, wrinkles=.45, fold=1.6, moles=6, spots=5, eyeshade=1.2, oil=1.35, lipbrown=.34,
                smile={"mouth-corner-puller": .14, "mouth-compression": .16, "mouth-retraction": .12, "eye-left-slit": .16, "eye-right-slit": .16},
                face={"head/head-square": .30, "head/head-fat": .25, "head/head-rectangular": .20, "chin/chin-width-max": .30, "chin/chin-prominent-more": .15, "cheek/?-cheek-bones-out": .25, "neck/neck-scale-horiz-more": .40, "neck/neck-double-more": .20, "eyebrows/eyebrows-trans-depth-more": .30, "eyes/?-eye-bag-max": .30, "eyes/?-eye-size-small": .10, "nose/nose-width2-max": .35, "nose/nose-width3-max": .30, "nose/nose-hump-morehump": .20, "nose/nose-scale-vert-incr": .10, "mouth/mouth-scale-horiz-incr": .15, "mouth/mouth-laugh-lines-in": .4, "asym/asym-nose-2-r": .3, "asym/asym-brown-2-l": .2}),
}


for _c in FACES.values():                                   # light under the skin turns dark tones redder than the paint, so they start out a little more yellow
    _r, _g, _b = (int(_c["tone"][q:q + 2], 16) for q in (1, 3, 5)); _k = max(0.0, min(1.0, (186 - _r) / 22)); _c["tone"] = f"#{round(_r * (1 - .035 * _k)):02x}{round(_g * (1 + .065 * _k)):02x}{round(_b * (1 + .075 * _k)):02x}"
    _c["oil"] = min(1.0, _c.get("oil", 1.0))
    _c["smile"] = {k: w * (.5 if k.startswith("eye-") else 1) for k, w in _c["smile"].items()}          # the sun makes eyes small enough


# ---- landmarks of MakeHuman's mesh: rings of vertices round the left eye (from the middle of the upper lid outwards) and round the mouth (from the middle of the upper lip to the left)
EYE = np.array([[6785, 6784, 6790, 6793, 6796, 6799, 6802, 6805, 6808, 6811, 11693, 6814, 6817, 6820, 6825, 6828, 6831, 6834, 11695, 6837, 6856, 6853, 6850, 6847, 6886, 6844, 6841, 6838],
    [11465, 11466, 11467, 11468, 11469, 11470, 11471, 11472, 11473, 11474, 11742, 11475, 11476, 11477, 11478, 11479, 11480, 11481, 11743, 11482, 11489, 11488, 11487, 11486, 11490, 11485, 11484, 11483],
    [6787, 6786, 6791, 6794, 6797, 6800, 6803, 6806, 6809, 6812, 11692, 6815, 6818, 6821, 6824, 6827, 6830, 6833, 11694, 6836, 6857, 6854, 6851, 6848, 6884, 6845, 6842, 6839],
    [6789, 6788, 6792, 6795, 6798, 6801, 6804, 6807, 6810, 6813, 11691, 6816, 6819, 6822, 6823, 6826, 6829, 6832, 11696, 6835, 6858, 6855, 6852, 6849, 6885, 6846, 6843, 6840],
    [11515, 11514, 11494, 11516, 11495, 11496, 11497, 11498, 11499, 11501, 11744, 11500, 11508, 11503, 11502, 11504, 11505, 11507, 11745, 11506, 11491, 11510, 11512, 11511, 11509, 11493, 11492, 11513],
    [6874, 6873, 6875, 6876, 6866, 6867, 6868, 6869, 6870, 6871, 11698, 6872, 6859, 6860, 6861, 6862, 6863, 6864, 11697, 6865, 6883, 6882, 6881, 6880, 6887, 6879, 6878, 6877],
    [6930, 6929, 6931, 6932, 6922, 6923, 6924, 6925, 6926, 6927, 11700, 6928, 6915, 6916, 6917, 6918, 6919, 6920, 11699, 6921, 6891, 6890, 6889, 6888, 6892, 6935, 6934, 6933],
    [6947, 6946, 6948, 6949, 6938, 6937, 6936, 6961, 6962, 6963, 11714, 7606, 7605, 6959, 6967, 11829, 11820, 11856, 11747, 11855, 6896, 6895, 6894, 6893, 6897, 6942, 6951, 6950],
    [6953, 6952, 6954, 6955, 6966, 6965, 6964, 6969, 6970, 6971, 11702, 6972, 7608, 7607, 7610, 11857, 11908, 11911, 11912, 7611, 6901, 6900, 6899, 6898, 6902, 6943, 6957, 6956]])
MOUTH = np.array([[520, 7267, 7268, 7261, 7262, 11962, 7263, 7181, 7180, 7196, 10399, 7194, 7195, 10376, 7205, 7206, 7266, 7265, 7264, 523, 517, 518, 519, 446, 445, 3708, 435, 434, 3731, 436, 420, 421, 516, 5360, 515, 514, 522, 521],
    [474, 7229, 7228, 7227, 7226, 11964, 7225, 7179, 7178, 7193, 10400, 7191, 7192, 10375, 7204, 7197, 7230, 7236, 7242, 493, 487, 481, 475, 437, 444, 3707, 432, 431, 3732, 433, 418, 419, 469, 5362, 470, 471, 472, 473],
    [468, 7224, 7221, 7218, 7213, 11955, 7209, 7177, 7176, 7190, 10401, 7188, 7189, 10374, 7203, 7198, 7231, 7237, 7243, 494, 488, 482, 476, 438, 443, 3706, 429, 428, 3733, 430, 416, 417, 449, 5353, 453, 459, 462, 465],
    [509, 7257, 7256, 7255, 7254, 11963, 7253, 7246, 7247, 7248, 10402, 7249, 7250, 10373, 7252, 7251, 7258, 7259, 7260, 513, 512, 511, 510, 502, 503, 3705, 501, 500, 3734, 499, 498, 497, 504, 5361, 505, 506, 507, 508],
    [467, 7223, 7220, 7217, 7212, 11954, 7208, 7175, 7174, 7187, 10403, 7185, 7186, 10372, 7202, 7199, 7232, 7238, 7244, 495, 489, 483, 477, 439, 442, 3704, 426, 425, 3735, 427, 414, 415, 448, 5352, 452, 458, 461, 464],
    [466, 7222, 7219, 7216, 7211, 11953, 7207, 7173, 7172, 7184, 10404, 7182, 7183, 10371, 7201, 7200, 7233, 7239, 7245, 496, 490, 484, 478, 440, 441, 3703, 423, 422, 3736, 424, 412, 413, 447, 5351, 451, 457, 460, 463],
    [455, 7214, 7210, 7215, 7169, 11956, 7170, 7171, 7168, 7167, 10405, 7162, 7163, 10370, 7164, 7165, 7166, 7235, 7241, 492, 486, 480, 406, 405, 404, 3702, 403, 402, 3737, 407, 408, 411, 410, 5354, 409, 456, 450, 454],
    [362, 7118, 7117, 7116, 11938, 11966, 11943, 7135, 7123, 7128, 11942, 7129, 7122, 11941, 7133, 7131, 7130, 11939, 11940, 5337, 5336, 5335, 370, 371, 373, 5338, 361, 369, 5339, 368, 363, 375, 5340, 5364, 5334, 355, 356, 357],
    [5342, 11945, 11946, 11947, 11948, 11965, 11944, 7134, 7137, 7138, 10406, 7139, 7140, 10369, 7159, 7160, 7161, 7234, 7240, 491, 485, 479, 401, 400, 399, 3701, 380, 379, 3738, 378, 377, 374, 5341, 5363, 5346, 5345, 5344, 5343]])


def mirror():
    """Number of the vertex on the other side of the face, for every vertex of the base mesh."""
    v = base().v; d, i = cKDTree(v).query(v * V(-1, 1, 1)); return i


# ---- noise in space (compiled)
_G = np.array([(1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1), (1, 0, -1), (-1, 0, -1), (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1), (1, 1, 0), (-1, 1, 0), (0, -1, 1), (0, -1, -1)], float)


@njit(fastmath=True, cache=True)
def _hash(i, j, k, s):
    q = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 1274126177) & 0xffffffff; q = ((q ^ (q >> 13)) * 1274126177) & 0xffffffff; q = ((q ^ (q >> 16)) * 2246822519) & 0xffffffff; return (q ^ (q >> 13)) & 0xffffffff


@njit(fastmath=True, cache=True, parallel=True)
def _noise(p, f, s, octaves, gain, out):
    for n in prange(len(p)):
        t = 0.0; a = 1.0; z = 0.0; fr = f
        for o in range(octaves):
            x, y, w = p[n, 0] * fr + 19.7 * o, p[n, 1] * fr - 7.3 * o, p[n, 2] * fr + 3.1 * o; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(w)); x -= i; y -= j; w -= k; u, v, r = x * x * x * (x * (x * 6 - 15) + 10), y * y * y * (y * (y * 6 - 15) + 10), w * w * w * (w * (w * 6 - 15) + 10); q = 0.0
            for b in range(8):
                e, g, h = b & 1, (b >> 1) & 1, b >> 2; d = _G[_hash(i + e, j + g, k + h, s + o) & 15]; q += (d[0] * (x - e) + d[1] * (y - g) + d[2] * (w - h)) * (u if e else 1 - u) * (v if g else 1 - v) * (r if h else 1 - r)
            t += q * a; z += a; a *= gain; fr *= 2.03
        out[n] = t / z * 1.5


def noise(p, size, seed=0, octaves=1, gain=.5):
    """Smooth noise, about -1..1, whose bumps are `size` long."""
    out = np.empty(len(p), np.float32); _noise(np.asarray(p, np.float32), 1 / size, seed, octaves, gain, out); return out


@njit(fastmath=True, cache=True, parallel=True)
def _cells(p, f, s, F, I):
    for n in prange(len(p)):
        x, y, z = p[n, 0] * f, p[n, 1] * f, p[n, 2] * f; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); a = b = 9.0; w = 0
        for u in range(i - 1, i + 2):
            for v in range(j - 1, j + 2):
                for r in range(k - 1, k + 2):
                    h = _hash(u, v, r, s); d = (u + (h & 1023) / 1023 - x) ** 2 + (v + ((h >> 10) & 1023) / 1023 - y) ** 2 + (r + ((h >> 20) & 1023) / 1023 - z) ** 2
                    if d < a: b = a; a = d; w = h
                    elif d < b: b = d
        F[n, 0] = np.sqrt(a) / f; F[n, 1] = np.sqrt(b) / f; h = _hash(w & 0xffff, w >> 16, 7, s); I[n] = (h & 0xffff) / 65535.


def cells(p, size, seed=0):
    """Scattered points, about `size` apart: distance to the nearest and to the second, and a random number of the nearest."""
    F = np.empty((len(p), 2), np.float32); I = np.empty(len(p), np.float32); _cells(np.asarray(p, np.float32), 1 / size, seed, F, I); return F[:, 0], F[:, 1], I


@njit(fastmath=True, cache=True)
def _raster(uv, val, W, H, out, hit):
    n = val.shape[2]
    for t in range(len(uv)):
        x0, y0, x1, y1, x2, y2 = uv[t, 0, 0] * W, (1 - uv[t, 0, 1]) * H, uv[t, 1, 0] * W, (1 - uv[t, 1, 1]) * H, uv[t, 2, 0] * W, (1 - uv[t, 2, 1]) * H; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-12: continue
        for j in range(max(int(min(y0, y1, y2) - 1), 0), min(int(max(y0, y1, y2) + 2), H)):
            for i in range(max(int(min(x0, x1, x2) - 1), 0), min(int(max(x0, x1, x2) + 2), W)):
                px, py = i + .5, j + .5; a = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / d; b = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / d; c = 1 - a - b
                if a < -.03 or b < -.03 or c < -.03: continue
                hit[j, i] = 1
                for k in range(n): out[j, i, k] = a * val[t, 0, k] + b * val[t, 1, k] + c * val[t, 2, k]


# ---- shape
def split(q, n):
    """Halves every edge like catmull(), in the same order of new vertices, but only averages: matrix (new x old) for values that must not be smoothed."""
    m = len(q); e = np.sort(np.stack([q, np.roll(q, -1, 1)], 2).reshape(-1, 2), 1); u = np.unique(e[:, 0] * n + e[:, 1]); k = len(u); return sp.vstack([sp.identity(n), sp.csr_matrix((np.full(2 * k, .5), (np.tile(np.arange(k), 2), np.r_[u // n, u % n])), (k, n)), sp.csr_matrix((np.full(4 * m, .25), (np.repeat(np.arange(m), 4), q.ravel())), (m, n))]).tocsr()


def split_corners(U): c = U.mean(1); return np.stack([np.stack([U[:, i], (U[:, i] + U[:, (i + 1) % 4]) / 2, c, (U[:, i - 1] + U[:, i]) / 2], 1) for i in range(4)], 1).reshape(-1, 4, U.shape[2])


bump = lambda x, s: np.exp(-(x / s) ** 2)


def region(p):
    """Numbers of the faces of the coarse mesh that this module draws: head, neck and the open collar."""
    f = p.shown(9., getattr(p, "neck_low", .055 if p.sex == "f" else .120)); return f[~(p.part["hand"] | p.part["arm"])[p.q[f]].any(1)]


class Head:
    """Skin of head, neck and open collar in the rest pose: four faces for every one of MakeHuman's, with the forms that it lacks."""
    def __init__(s, p, look):
        s.p, s.look = p, look; b = p.B; n = len(p.v); s.Es = [p.v[b.joints[f"eye.{x}____head"]].mean(0) for x in "LR"]; s.E = (s.Es[0] + s.Es[1]) / 2; s.u = np.linalg.norm(s.Es[0] - s.Es[1]) / .060; s.R = np.linalg.norm(p.v[np.unique(b.q[b.group("helper-l-eye")])] - s.Es[0], axis=1).mean() * .985; s.sex = p.sex; s.rng = np.random.default_rng(look["seed"] + 40)
        f = region(p); q = p.q[f]; keep = np.ones(len(q), bool)
        for ring, seed in ((EYE[0], 8014), (mirror()[EYE[0]], mirror()[8014])):                                 # behind the eyeballs lies a pocket that nobody sees: only its first two rows are kept
            wall = np.zeros(n, bool); wall[ring] = True; pocket = np.zeros(n, bool); pocket[seed] = True
            for _ in range(40): t = pocket[q].any(1); new = np.zeros(n, bool); new[q[t]] = True; new &= ~wall; pocket |= new
            near = np.zeros(n, bool); near[ring] = True
            for _ in range(2): near[q[near[q].any(1)]] = True
            keep &= ~(pocket[q].all(1) & ~near[q].all(1))
        s.v0 = p.v + s.rest_shape(); q = q[keep]; s.f = f[keep]; s.hollow(q, n); s.S, Q = catmull(q, n); lin_ = split(q, n); use, inv = np.unique(Q, return_inverse=True); s.S = s.S[use].tocsr(); lin_ = lin_[use]; s.Q = inv.reshape(-1, 4); s.uv = split_corners(p.B.uv[p.quv[s.f]])
        rows = s.inner(3); wall = np.zeros(n, bool); wall[MOUTH[0]] = True; deep = np.zeros(n, bool); deep[rows[0]] = True          # lining of the mouth: everything behind the lip line
        for _ in range(60): t = deep[q].any(1); new = np.zeros(n, bool); new[q[t]] = True; deep |= new & ~wall
        s.inside = np.repeat(deep[q].any(1), 4)
        # rings as coordinates: how many rows from the lid margin or the lip line, and where along it
        M = mirror(); A = np.zeros((n, 6)); A[:, [0, 3]] = 12.
        for rings, col, sides in ((EYE, 0, (None, M)), (MOUTH, 3, (None,))):
            k = rings.shape[1]; t = np.arange(k) / k * 2 * np.pi
            for i in range(len(rings) - 1, -1, -1):
                for sd in sides: r = rings[i] if sd is None else sd[rings[i]]; A[r, col] = i; A[r, col + 1], A[r, col + 2] = np.cos(t), np.sin(t)
        A = lin_ @ A; ang = lambda c, k: (np.arctan2(A[:, c + 1], A[:, c]) / (2 * np.pi) * k) % k; s.er, s.ea, s.mr, s.ma = A[:, 0], ang(1, 28), A[:, 3], ang(4, 38); s.trig = A[:, [1, 2, 4, 5]]
        s.T = np.r_[s.Q[:, [0, 1, 2]], s.Q[:, [0, 2, 3]]]; s.hol = lin_ @ s.hol; s.x0 = s.S @ s.v0; s.N0 = vnormals(s.x0, s.T); s.earx = np.abs(s.mm(s.x0)[(np.abs(s.mm(s.x0)[:, 2]) < 25) & (s.mm(s.x0)[:, 1] > 30) & (s.mm(s.x0)[:, 1] < 110)][:, 0]).max(); s.d = s.sculpt(); s.x = s.x0 + s.d; s.N = vnormals(s.x, s.T)

    def stamp(s): return hashlib.sha1(repr((sorted((k, repr(v)) for k, v in s.look.items()), round(s.p.height, 4), CODE)).encode()).hexdigest()[:8]
    def mm(s, x): return (x - s.E) * 1000 / s.u
    def at(s, i): return s.mm(s.v0[[i]])[0]

    def rest_shape(s):
        """Corrections of the coarse mesh: lips that meet, lids that lie closer to the eyeball. Offsets in metres."""
        p, L = s.p, s.look; v = s.mm(p.v); d = np.zeros_like(v); M = mirror()
        # lips: upper and lower line move to a common one; rows behind and in front of it follow less and less
        up, lo = np.r_[MOUTH[0][28:], MOUTH[0][:11]], MOUTH[0][10:29][::-1]; o = np.argsort(v[up, 0]); q = np.argsort(v[lo, 0]); X = v[MOUTH[0], 0]; zu, zl = np.interp(X, v[up[o], 0], v[up[o], 2]), np.interp(X, v[lo[q], 0], v[lo[q], 2]); yu, yl = np.interp(X, v[up[o], 0], v[up[o], 1]), np.interp(X, v[lo[q], 0], v[lo[q], 1]); part = L.get("part", 0.0)
        k = np.arange(38); upper = (k <= 9) | (k >= 29); lower = (k >= 11) & (k <= 27); t = np.where(upper, 1.0, np.where(lower, -1.0, 0.0)); gap = zu - zl; mz = zl + gap * .5; my = np.minimum(yu, yl) * .7 + np.maximum(yu, yl) * .3; dz = np.where(t != 0, mz - t * .22 - v[MOUTH[0], 2], 0); dy = np.where(t != 0, my - v[MOUTH[0], 1], 0)
        if not part:
            for r, w in ((0, 1.0), (1, .72), (2, .42), (3, .18)): d[MOUTH[r], 2] += dz * w; d[MOUTH[r], 1] += dy * w * .8
            for r, w in zip(s.inner(4), (.9, .5, .25, .1)): d[r, 2] += dz * w; d[r, 1] += dy * w * .6
        rest = sum(p.target(f"expression/units/asian/{q}") * w for q, w in L.get("smile", {}).items()); s.lipline = s.mm(p.v - rest)[MOUTH[0][0], 2]
        # MakeHuman's lips pout: they go back, become a little lower and wider
        k = L.get("calm", 1.0); line = np.interp(X, X[o_ := np.argsort(X)], (v[MOUTH[0], 2] + d[MOUTH[0], 2])[o_])
        hw = .72 * np.abs(v[MOUTH[0], 0]).max()
        for r, w in enumerate((1, 1, 1, .95, .82, .60, .36, .16)): i = MOUTH[r]; m_ = np.clip(1 - (v[i, 0] / hw) ** 2, 0, 1); d[i, 1] += 1.7 * k * w * m_; d[i, 2] -= .13 * k * w * (v[i, 2] - line); d[i, 0] += .045 * k * w * v[i, 0]
        for j, r in enumerate(s.inner(5)): c_ = np.clip(1 - (v[r, 0] / hw) ** 2, 0, 1); d[r, 1] += 1.7 * k * c_ + (0, 1.6, 2.2, 2.2, 2.2)[j] * (1 - c_); d[r, 0] += .045 * k * v[r, 0] * (1 if j == 0 else .3)          # behind the corners the lining stays well behind the lips, a smile pulls them back
        # lids: MakeHuman leaves nearly three millimetres between their front edge and the eye
        for sd, e in ((None, s.Es[0]), (M, s.Es[1])):
            c = s.mm(e[None])[0]
            for r, w in ((0, 1.0), (1, 1.0), (2, .9), (3, .75), (4, .55), (5, .35), (6, .15)):
                i = EYE[r] if sd is None else sd[EYE[r]]; a = v[i] - c; l = np.linalg.norm(a, axis=1); k = np.arange(28); tt = ((k - 22) % 28) / 14; inner = np.minimum(np.abs(tt), np.abs(tt - 2)); j = ss(.10, .32, inner); d[i] -= a / l[:, None] * (np.maximum(l - s.R * 1000 / s.u - 1.75 - .45 * r, 0) * w * j * L.get("hug", .75))[:, None]
        k = L.get("lidrest", .045); return d * s.u / 1000 + sum(p.target(f"expression/units/asian/eye-{q}-closure") for q in ("left", "right")) * k

    def inner(s, n):
        """Rows of vertices behind the lip line, going into the mouth."""
        if hasattr(s, "_in"): return s._in[:n]
        q = s.p.q; at = {}
        for f in q[np.isin(q, np.where(np.abs(s.mm(s.p.v)[:, 2] + 65) < 60)[0]).all(1)].tolist():
            for a, b in zip(f, f[1:] + f[:1]): at.setdefault((min(a, b), max(a, b)), []).append(f)
        rows = [MOUTH[0]]; seen = set(MOUTH[0].tolist()) | set(MOUTH[1].tolist())
        for _ in range(5):
            r = rows[-1]; new = []
            for i in range(38):
                a, b = int(r[i]), int(r[(i + 1) % 38]); f = next(t for t in at[(min(a, b), max(a, b))] if not (set(t) - {a, b}) & seen); j = f.index(a); c = f[(j + 1) % 4]; new.append(c if c != b else f[(j - 1) % 4])
            rows.append(np.array(new)); seen |= set(new)
        s._in = rows[1:]; return s._in[:n]

    def hollow(s, q, n):
        """How deep every place lies compared with its surroundings, at a small and a large scale: folds, nostrils, corners of eyes and mouth."""
        e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; e = np.r_[e, e[:, ::-1]]; A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A.data[:] = 1; A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; N = vnormals(s.v0, T); x = s.v0; out = []
        for k in range(1, 26):
            x = A @ x
            if k in (3, 25): out.append(((x - s.v0) * N).sum(1) * 1000 / s.u)
        s.hol = np.stack(out, 1)

    CROP = (.7505, .3698, .2355)                            # part of MakeHuman's map that holds the face: 0.115 mm a pixel at 2048
    AXIS, LOW, TALL = 78., -262., 372.                      # the other map is a cylinder round a vertical line this far behind the eyes, from this height, this high

    def maps(s):
        """Corner coordinates in the face map (far outside where a face is not on it) and in the round map."""
        u0, v0, k = s.CROP; f = (s.uv - V(u0, v0)) / k; f = np.where((s.inside | (s.uv[:, :, 0].min(1) < .74))[:, None, None], -9., f); P = s.mm(s.x)[s.Q]; th = np.arctan2(P[..., 0], -(P[..., 1] - s.AXIS)) / (2 * np.pi); th = th + np.where(th - th[:, :1] > .5, -1, 0) + np.where(th - th[:, :1] < -.5, 1, 0); return f, np.stack([th + .5, (P[..., 2] - s.LOW) / s.TALL], 2)

    def nostril(s): P = s.mm(s.x); tip = s.at(5054); return (s.hol[:, 0] > .60) & (np.abs(np.abs(P[:, 0]) - 7) < 7) & (np.abs(P[:, 2] - tip[2] + 7) < 6.5) & (P[:, 1] > tip[1] + 6) & (P[:, 1] < 12)

    def flat(s):
        """Corner coordinates in the picture for the page: a cylinder that gives the face most of the room. The top strip is kept for eyes, teeth and the like."""
        P = s.mm(s.x)[s.Q]; th = np.arctan2(P[..., 0], -(P[..., 1] - s.AXIS)); a = th[:, :1]; th = np.where(th - a > np.pi, th - 2 * np.pi, np.where(th - a < -np.pi, th + 2 * np.pi, th)); q = np.clip(np.abs(th) / np.pi, 0, 1); return np.stack([.5 + .488 * np.sign(th) * (1 - (1 - q) ** 2.2), STRIP * np.interp(P[..., 2], [-262, -128, 72, 116], [.006, .11, .92, .994])], 2)

    def field(s, which, W, H):
        """Position, normal and ring coordinates for every pixel of one of the two maps: (flat values, mask)."""
        n = len(s.x); S2, Q2 = catmull(s.Q, n); L2 = split(s.Q, n); x = S2 @ s.x; T = np.r_[Q2[:, [0, 1, 2]], Q2[:, [0, 2, 3]]]; N = vnormals(x, T); A = L2 @ np.c_[s.er, s.trig[:, :2], s.mr, s.trig[:, 2:], s.hol]; val = np.c_[s.mm(x), N, A].astype(np.float32); uv = split_corners(s.flat() if which == 2 else s.maps()[which]); ok = ~np.repeat(s.inside, 4)
        if which: ok &= ~np.repeat(s.nostril()[s.Q].all(1), 4)
        uv, Q2 = uv[ok], Q2[ok]
        uv = np.r_[uv[:, [0, 1, 2]], uv[:, [0, 2, 3]]]; T = np.r_[Q2[:, [0, 1, 2]], Q2[:, [0, 2, 3]]]
        if which == 1: over = uv[..., 0].max(1) > 1; under = uv[..., 0].min(1) < 0; uv, T = np.r_[uv, uv[over] - V(1, 0), uv[under] + V(1, 0)], np.r_[T, T[over], T[under]]
        elif which == 0: k = uv[..., 0].min(1) > -1; uv, T = uv[k], T[k]
        if which: c, nr = val[T][:, :, :3].mean(1), val[T][:, :, 3:6].mean(1); l = np.hypot(c[:, 0], c[:, 1] - s.AXIS); o = np.argsort(l + 30 * np.minimum((nr[:, 0] * c[:, 0] + nr[:, 1] * (c[:, 1] - s.AXIS)) / l, .3), kind="stable"); uv, T = uv[o], T[o]          # where the surface lies in folds the outermost one is painted last
        out = np.zeros((H, W, val.shape[1]), np.float32); hit = np.zeros((H, W), np.uint8); _raster(uv, val[T], W, H, out, hit); hit = hit > 0; return out[hit], hit

    def sculpt(s):
        """Displacements in metres of what MakeHuman's smooth head has no words for."""
        L = s.look; P = s.mm(s.x0); x, y, z = P.T; ax = np.abs(x); N = s.N0; er, mr = s.er, s.mr; front = ss(12, 0, y); h = np.zeros(len(P)); D = np.zeros((len(P), 3)); lid = L.get("lid", {})
        # upper lid: t runs from the inner corner to the outer; the crease comes close to the lashes at the inner corner
        t = ((s.ea - 22) % 28) / 14; up = ss(-.02, .10, t) * ss(1.06, .90, t); low = ss(1.0, 1.14, t) * ss(2.0, 1.86, t); on = er < 10
        c = np.interp(t, [0, .25, .6, 1.0], np.array([lid.get("inner", 1.8), lid.get("mid", 3.5), lid.get("mid", 3.5) + .1, lid.get("outer", 3.4)])); g = er - c; deep = lid.get("deep", 1.0)
        h += on * up * (-1.0 * deep * bump(g, .60) + .75 * deep * bump(g - 1.55, .95)); D[:, 2] -= on * up * .55 * deep * bump(g - 1.2, .8)
        h += on * low * (.50 * L.get("roll", 1.0) * bump(er - 1.8, 1.0) - .40 * bump(er - 4.3, 1.2))
        # mouth: ridge round the lips, cupid's bow, soft cushions, hollow under the lower lip and at the corners
        m = mr < 10; w = np.where(s.ma < 19, s.ma, 38 - s.ma); hi = ss(10.6, 9.4, w); lo = 1 - hi; hi = hi * ss(10, 8.5, w); lo = lo * ss(10, 11.5, w); sm = L.get("lipform", 1.0)
        h += m * sm * (hi * (.32 * bump(mr - 5.9, .55) + .45 * bump(mr - 3.2, 1.3) * bump(ax, 4.0) - .16 * bump(mr - 4.2, 1.2) * bump(ax - 6.5, 2.2)) + lo * (.40 * bump(mr - 3.6, 1.3) * bump(ax - 6.0, 4.2) - .22 * bump(mr - 3.4, 1.6) * bump(ax, 1.5) + .10 * bump(mr - 6.0, .5)))
        sub = s.at(343); bow = s.at(466); ph = ss(bow[2] - 1.5, bow[2] + 2.5, z) * ss(sub[2] + 2.5, sub[2] - 1.5, z) * front; h += ph * (.55 * bump(ax - 4.6, 1.7) - .55 * bump(ax, 2.6)) * L.get("philtrum", 1.0)
        chin = s.at(491); h += front * (-.55 * bump(z - chin[2] - .5, 3.2) * bump(ax, 11)); cor = s.at(10405); h += front * -.55 * bump(ax - cor[0] - 2.0, 2.6) * bump(z - cor[2] + .5, 3.4)
        # fold from the wing of the nose to the corner of the mouth: hollow, with the cheek standing a little out beside it
        al = s.at(7119); a, b_ = V(al[0] + 2.5, al[2] + 5), V(cor[0] + 6.5, cor[2] + 1.5); f = np.clip((a[1] - z) / (a[1] - b_[1]), 0, 1); line = a[0] + (b_[0] - a[0]) * f ** 1.25; on = ss(a[1] + 6, a[1] - 1, z) * ss(b_[1] - 8, b_[1] + 3, z) * front; k = L.get("fold", 1.0); h += on * k * (-.55 * bump(ax - line, 2.4) + .55 * bump(ax - line - 7, 5.5))
        # nothing on a living face is perfectly even
        h += front * ss(2.5, 6, np.minimum(er, mr)) * (.22 * noise(P, 15, L["seed"]) + .09 * noise(P, 6.5, L["seed"] + 9))
        return (N * h[:, None] + D) * s.u / 1000


# ---- eyes
IRIS = .0056                                                # radius of the iris; MakeHuman's eyeballs are larger than real ones, so it is measured in metres and not as an angle


def eyeball(R, u=1.0, m=48):
    """Eye looking along -y, with its iris set back a little and slightly hollow. Vertices, quads, 1 for the faces of the iris."""
    al = math.asin(IRIS * u / R); a = np.r_[np.linspace(0, 1, 9)[:-1] * al, al * np.array([1.0, 1.03, 1.12, 1.3]), np.linspace(al * 1.6, 2.2, 14)]; v = []
    for t in a:
        r = R - (.00075 * u * (1 - (t / al) ** 2) ** .5 + .00022 * u if t < al * .999 else 0.0); b = np.arange(m) * 2 * np.pi / m; v.append(np.stack([r * math.sin(t) * np.cos(b), np.full(m, -r * math.cos(t)), r * math.sin(t) * np.sin(b)], 1))
    n = len(a); i = np.arange((n - 1) * m).reshape(n - 1, m); j = np.roll(i, -1, 1); f = np.stack([i, i + m, j + m, j], 2).reshape(-1, 4); return np.concatenate(v), f, np.repeat((np.arange(n - 1) < 8).astype(int), m)


# ---- colour and fine relief of the skin
# optical density of pigment, blood, plain darkness and the bluish shade of shaved hair in red, green and blue
MELANIN, BLOOD, DARK, BEARD = V(.60, .82, 1.0), V(.13, 1.0, .50), V(1, 1, 1.0), V(1.0, .90, .78)
STRIP = .87                                                 # share of the page picture's height that skin takes
NC = 14                                                     # numbers for every pixel: position 3, normal 3, eye rows and turn 3, mouth rows and turn 3, hollows 2


def paint(s, val, scalp=None):
    """Colour (linear) and detail (height in millimetres, roughness, thinness) of the skin at the given places."""
    L = s.look; sd = L["seed"]; g = lambda a, b, c, d: np.exp(-((ax - a) / c) ** 2 - ((z - b) / d) ** 2); P, N = val[:, :3], val[:, 3:6]; x, y, z = P.T; ax = np.abs(x); er, mr = val[:, 6], val[:, 9]; F = s.sex == "f"; mk = L.get("makeup", 0.0); age = L.get("age", 20)
    tip, sub, cor, chin, low, wing, bow = (s.at(i) for i in (5054, 343, 10405, 5211, 747, 7119, 466)); t = ((np.arctan2(val[:, 8], val[:, 7]) / (2 * np.pi) * 28 - 22) % 28) / 14; upper = ss(-.02, .10, t) * ss(1.06, .92, t); lower = ss(.98, 1.12, t) * ss(2.02, 1.90, t)
    front = ss(45, 15, y); face = front * ss(low[2] - 6, low[2] + 6, z); seam = s.at(520)[2]; hol, broad = np.clip(val[:, 12] / 1.1, -1, 1.6), np.clip(val[:, 13] / 5.5, -1, 1.6)
    dm, dh, dn, db = (np.zeros(len(P), np.float32) for _ in range(4)); n = lambda size, k, o=1: noise(P, size, sd * 31 + k, o)
    # broad zones: blood in nose, cheeks, chin and ears; pigment round eyes and mouth, on forehead and temples
    fl = L.get("flush", 1.0); nose = g(0, tip[2] - 1, 9, 9) * face + .8 * g(wing[0], wing[2], 6, 7) * face; cheek = g(37, tip[2] + 1, 15, 14) * face; ear = ss(s.earx - 9, s.earx - 2, ax) * ss(34, 26, np.abs(z + 8)) * ss(40, 55, y)
    dh += fl * (.17 * nose + .15 * cheek * (1 + mk) + .07 * g(0, chin[2] + 4, 13, 9) * face + .20 * ear) - .05 * g(0, 45, 40, 18) * front; dm += .06 * ss(28, 60, z) * front + .05 * ss(45, 62, ax) * ss(-20, 25, z) * front - .04 * g(33, -18, 14, 9) * face
    dm += L.get("mouthshade", .8) * face * (.12 * np.exp(-(np.maximum(mr - 6.2, 0) / 3.2) ** 2) * (mr > 5.5) * (mr < 11.9) + .06 * g(cor[0], cor[2] - 6, 10, 9))
    sock = np.exp(-((ax - 28) / 21) ** 2 - ((z - 2) / 13) ** 2) * face; dk = L.get("eyeshade", .8); lid = er < 11.9; dm += dk * (.10 * sock + .13 * lid * upper * bump(er - 2.6, 2.8) + .08 * lid * lower * bump(er - 3.6, 2.4) + .10 * g(14.5, -3, 4.5, 6) * face); dh += dk * (.09 * lid * lower * bump(er - 3.2, 2.6) + .05 * sock); dn += dk * .03 * g(24, -13, 11, 4.5) * face
    dm += .05 * ss(low[2] + 4, low[2] - 14, z) - .02; dh -= .05 * ss(low[2] + 4, low[2] - 14, z)                                      # neck: a little darker and less red
    # patches of every size, never even
    m1, m2, m3, m4 = n(17, 1, 2), n(6.5, 2, 2), n(2.3, 3, 2), n(.8, 4, 2); mot = L.get("mottle", 1.0); dm += mot * (.055 * m1 + .050 * m2 + .045 * m3 + .045 * m4 + .030 * n(.36, 8)); dh += mot * (.060 * n(11, 5, 2) + .070 * n(3.6, 6, 2) + .065 * n(1.4, 7, 2)) * (.7 + .6 * cheek + .6 * nose)
    # folds collect shade and blood
    h1, h2 = np.clip(hol, 0, 1.6) * (.25 + .75 * face), np.clip(broad, 0, 1.6) * face; dh += .05 * h1 + .03 * h2; dm += .08 * h1; dn += .09 * h1 + .04 * h2; hole = ss(.55, 1.15, val[:, 12]) * g(7.0, tip[2] - 7, 7, 5.5) * face; hole = hole * L.get("holes", 1.0); dn += 2.2 * hole; dh += .6 * hole
    # lids: pink edge, dark roots of the lashes, eyeliner
    edge = lid * ss(.9, .1, er); dh += .22 * edge * front; root = lid * upper * bump(er - .75, .42) + lid * lower * .30 * bump(er - .7, .45); dn += root * (.55 + .8 * L.get("liner", mk * .8)) * front; dm += lid * upper * bump(er - 2.4, 1.9) * L.get("shadow", 0.0)
    # spots: moles, freckles, traces of pimples
    r = np.random.default_rng(sd + 77); X = s.mm(s.x); ok = np.where((X[:, 1] < 40) & (X[:, 2] > low[2] - 45) & (X[:, 2] < 52) & (s.er > 6) & (s.mr > 8))[0]; tree = cKDTree(P)
    def spot(c, rad, soft): i = np.array(tree.query_ball_point(c, rad + 3 * soft)); return (i, ss(rad + soft, rad - soft, np.linalg.norm(P[i] - c, axis=1) + .25 * rad * noise(P[i], rad, sd) if len(i) else 0)) if len(i) else (np.zeros(0, int), np.zeros(0))
    for c in X[r.choice(ok, L.get("moles", 4))]: i, w = spot(c, r.uniform(.35, .85), .22); dm[i] += w * r.uniform(.6, 1.2); dn[i] += w * r.uniform(.15, .5)
    d, _, u = cells(P, 5.2, sd + 21); q = (u < .30) * ss(.62, .22, d / (.55 + 1.2 * u)) * front; dm += .16 * q * L.get("specks", 1.0)          # specks that only show from close by
    spots = L.get("spots", 5)
    if spots:
        w = np.exp(-((np.abs(X[ok, 0]) - 34) / 18) ** 2 - ((X[ok, 2] + 45) / 26) ** 2) + .5 * np.exp(-(X[ok, 0] / 30) ** 2 - ((X[ok, 2] - 35) / 14) ** 2) + .5 * np.exp(-(X[ok, 0] / 16) ** 2 - ((X[ok, 2] - chin[2]) / 10) ** 2)
        for c in X[r.choice(ok, spots, p=w / w.sum())]: fresh = r.random() < .45; i, k = spot(c, r.uniform(.5, 1.2), .55); dh[i] += k * (.24 if fresh else .10); dm[i] += k * (.03 if fresh else .15)
    if L.get("freckles", 0): d, _, u = cells(P, 2.6, sd + 5); w = np.exp(-((ax - 26) / 20) ** 2 - ((z + 24) / 13) ** 2) * face; dm += .45 * L["freckles"] * ss(.62, .30, d / (.45 + .55 * u)) * (u < .55) * ss(.1, .6, w + .25 * m2)
    # beard: a bluish shade under the skin and single short hairs
    if L.get("beard", 0):
        b = L["beard"]; mou = ss(sub[2] + 1, sub[2] - 4, z) * ss(6.0, 7.0, mr) * ss(cor[0] + 7, cor[0] - 3, ax) * (z > seam) * (.55 + .45 * ss(2, 8, ax)); ch = np.exp(-(ax / 17) ** 4) * ss(seam - 8, seam - 15, z) * ss(low[2] - 14, low[2] - 2, z) * ss(6.2, 7.2, mr); jaw = ss(cor[2] + 6, cor[2] - 12, z) * ss(low[2] - 20, low[2] - 4, z) * ss(20, 40, ax) * ss(75, 50, y) * L.get("jawbeard", .35); m = np.clip(np.maximum(np.maximum(mou, ch), jaw), 0, 1) * front * (1 + .35 * m2); db += b * .22 * m; dn += .45 * L.get("moustache", 0) * mou * front
        d, _, u = cells(P, 1.05, sd + 9); dn += b * 1.1 * ss(.17, .07, d) * (u < .75) * np.clip(m * 1.3, 0, 1)
    b = brow_shade(s, P) * (er > 5); dm += .24 * b; dn += .16 * b                                      # roots of the brows
    if scalp is not None: dn += scalp(P)
    # lips
    e = mr + .30 * n(2.4, 11) + .12 * n(.9, 12); lip = ss(6.35, 5.35, e) * front; up = z > np.interp(ax, [0, cor[0]], [seam, cor[2]]); red = L.get("lipblood", .38 if F else .24) + .45 * mk; stripe = np.cos(2 * np.pi * (x + .55 * n(3.0, 13)) / 1.35); stripe = .6 * stripe + .4 * np.cos(2 * np.pi * (x + .5 * n(2.2, 14)) / .62); fade = ss(0, 1.4, mr) * ss(6.3, 4.6, mr)
    dh = dh * (1 - .7 * lip) + lip * red * (1 + .10 * stripe * fade + .12 * n(4, 15)); dm = dm * (1 - .6 * lip) + lip * (L.get("lipbrown", .16 if F else .20) + .07 * up); dn += lip * (L.get("lipdark", .12 if F else .15) * (1 - .5 * mk) + .06 * up + .05 * stripe * fade + .30 * ss(.36, .05, mr) + .08 * ss(1.6, .3, mr)); dm -= .05 * bump(mr - 6.9, .6) * front * ~up * 0 + .05 * bump(mr - 6.8, .55) * front * up          # a lighter seam above the upper lip
    if L.get("liptint", 0): dh += lip * ss(5.2, 1.5, mr) * .5 * L["liptint"]
    tone = lin(L["tone"]); l_ = tone @ V(.2126, .7152, .0722); k = .08 + .10 * float(ss(.30, .10, l_)); tone = tone * (1 - k) + l_ * k; c = tone * np.exp(-(dm[:, None] * MELANIN + dh[:, None] * BLOOD + dn[:, None] * DARK + db[:, None] * BEARD))
    # relief: pores, a net of fine lines, creases of the lips, wrinkles that come with age
    oily = np.clip(.95 * nose + .48 * g(0, 38, 30, 15) * front + .45 * g(24, tip[2] + 6, 12, 14) * face + .5 * g(0, chin[2] + 3, 12, 8) * face, 0, 1); pore = np.clip(1.0 * nose + .85 * g(21, tip[2] + 1, 14, 15) * face + .45 * g(0, 40, 36, 18) * front + .5 * g(0, chin[2] + 3, 14, 10) * face + .16, 0, 1) * L.get("pores", 1.0) * (1 - lip) * ss(2.5, 6, er)
    d, d2, u = cells(P, .92, sd + 3); q = (.35 + .65 * u); h = -.075 * pore * q * np.exp(-(d / (.12 + .08 * q)) ** 2); c *= (1 - .26 * pore * q * np.exp(-(d / .21) ** 2))[:, None]; a1, a2, _ = cells(P * V(1, 1, 1.35), .62, sd + 4); h -= .010 * np.exp(-((a2 - a1) / .09) ** 2) * (1 - lip); h += .016 * n(.34, 21) + .034 * n(1.5, 22, 2) * (1 - .5 * lip)
    h += lip * fade * .045 * stripe; w = ss(24, 50, age); wr = L.get("wrinkles", w); h -= lid * (upper * .020 * (np.cos(2 * np.pi * (er * 1.45 + .35 * m2)) > .75) * ss(2.5, 5, er) + lower * (.018 + .05 * wr) * np.maximum(0, np.cos(2 * np.pi * (er * .62 + .22 * m2))) ** 6 * ss(2, 4, er)) * front
    if wr > .02:
        f = np.maximum(0, np.cos(2 * np.pi * ((z + 3.5 * n(28, 31)) / 10.5))) ** 14; h -= .10 * wr * f * g(0, 40, 36, 15) * front * (.6 + .5 * n(12, 32)); a = np.degrees(np.arctan2(z + 1, ax - 40)); crow = np.maximum(0, np.cos(2 * np.pi * (a / 21 + .12 * m2))) ** 12 * ss(3, 7, ax - 40) * ss(24, 12, ax - 40) * ss(48, 30, np.abs(a)); h -= .10 * wr * crow * front
    h -= .05 * np.maximum(0, np.cos(2 * np.pi * (z + .10 * ax + 2.2 * n(25, 33)) / 19)) ** 20 * ss(low[2] - 12, low[2] - 24, z) * ss(60, 30, y) * (.8 + 1.2 * wr)
    rough = .48 - .15 * oily * L.get("oil", 1.0) + .07 * m3 + .08 * n(.55, 23) - .06 * lip * (1 + .6 * mk) - .12 * edge - .06 * lid * upper * ss(4, 1, er) + .05 * pore * np.exp(-(d / .2) ** 2)
    return c, np.stack([h, np.clip(rough, .18, .8), np.clip(ear + .3 * nose, 0, 1)], 1)


# ---- pictures on disk
def _save(a, path):
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = f"{path}.{os.getpid()}.png"; Image.fromarray(a).save(tmp, compress_level=3); os.replace(tmp, path); return path


def flood(a, hit):
    """Empty pixels take the colour of the nearest covered one."""
    i = distance_transform_edt(~hit, return_distances=False, return_indices=True); return a[i[0], i[1]]


HIGH = .16                                                  # millimetres of relief that half the range of the height channel stands for


def pictures(s, px=2048, scalp=None, folder=None):
    """Paints both maps: colour and detail (height, roughness, thinness). Returns [(colour file, detail file), ...] for the face map and the round map."""
    out = []
    for which, (W, H) in enumerate(((px, px), (px, int(px * .7) // 2 * 2))):
        paths = [os.path.join(folder or DIR, f"face_{s.look['id']}_{px}_{s.stamp()}_{'fr'[which]}{k}.png") for k in "cd"]
        if not all(map(os.path.exists, paths)):
            val, hit = s.field(which, W, H); c, d = paint(s, val, scalp); a, b = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32); a[hit] = srgb(c); d[:, 0] = np.clip(d[:, 0] / (2 * HIGH) + .5, 0, 1); b[hit] = d; g = np.random.default_rng(1).random((H, W, 1)) - .5
            for v, f in ((a, paths[0]), (b, paths[1])): _save((np.clip(flood(v, hit) * 255 + .5 + g * .9, 0, 255)).astype(np.uint8), f)
        out.append(paths)
    return out


# ---- eyes
def eye_picture(look, ratio, px=1024, folder=None):
    """Front half of the eyeball seen from the front: iris with fibres and dark rim, white with veins. `ratio` is the radius of the iris in eyeball radii."""
    k = (look.get("iris", "#4a2a17"), look.get("rim", "#1f110a"), look["seed"], round(ratio, 4), look.get("pupil", .31), look.get("white", 1.0)); path = os.path.join(folder or DIR, f"eye_{look['id']}_{px}_{hashlib.sha1(repr((k, CODE)).encode()).hexdigest()[:8]}.png")
    if os.path.exists(path): return path
    yy, xx = np.mgrid[0:px, 0:px]; X = ((xx + .5) / px * 2 - 1).ravel(); Z = (1 - (yy + .5) / px * 2).ravel(); R = np.hypot(X, Z); r = R / ratio; th = np.arctan2(Z, X); sd = look["seed"] * 7; cs, sn = np.cos(th), np.sin(th); n = lambda a, b, size, k, o=2: noise(np.stack([cs * a, sn * a, r * b], 1), size, sd + k, o)
    warp = .06 * n(3, 2, 1.2, 1); q = r + warp * .4; pu = k[4]; i, o = lin(k[0]), lin(k[1]); fib = n(26, 3.0, 1.0, 2, 3); fine = n(60, 4.0, 1.0, 3, 2); crypt = ss(.30, .62, n(9, 5.0, 1.0, 4, 2)) * ss(pu + .05, pu + .18, q) * ss(.92, .70, q); ring = np.exp(-((q - (pu + .20)) / .07) ** 2)
    m = ss(pu + .04, .86, q)[:, None]; c = i * (1 - m) + o * m * 1.35; c = c * (1 + .75 * np.clip(fib, -1, 1) + .35 * np.clip(fine, -1, 1))[:, None]; c = c * (1 - .55 * crypt)[:, None] * (1 + .45 * ring)[:, None]; c = c * (1 - .72 * ss(.80, .99, r))[:, None]; c = c * (1 - ss(pu + .035, pu - .01, r + .010 * n(12, 0, 1, 5)))[:, None] + V(.0012, .001, .001)
    p = np.stack([X, Z, 0 * X], 1); side = ss(.42, .95, np.abs(X)); w = V(.62, .575, .535) * k[5]; vein = ss(.80, .985, 1 - np.abs(noise(p + .05 * noise(p, .16, sd + 8, 2)[:, None], .20, sd + 9, 3)) * 2.2) * ss(ratio * 1.15, .75, R) * (.25 + .75 * side); s = w * (1 - .10 * side[:, None] * V(.4, 1.1, 1.4)) * (1 + .03 * noise(p, .22, sd + 10, 2))[:, None]; s = s * (1 - .42 * vein[:, None] * V(.25, 1.0, .95)); s = s * (1 - .30 * ss(.75, 1.0, R)[:, None] * V(.5, 1, 1))
    e = ss(.935, 1.045, r)[:, None]; c = np.clip(c, 0, 1) * (1 - e) + s * (1 - .28 * ss(1.18, 1.0, r))[:, None] * e; return _save((srgb(c).reshape(px, px, 3) * 255 + .5).astype(np.uint8), path)


def eyeshell(R, u=1.0, m=48):
    """Tear film over the white and the bulging cornea in front of the iris."""
    al = math.asin(IRIS * u / R); a = np.r_[np.linspace(0, 1.18, 11) * al, np.linspace(al * 1.35, 1.75, 10)]; r = R + .00006 * u + .00105 * u * np.maximum(0, 1 - (a / (al * 1.17)) ** 2) ** 1.25; b = np.arange(m) * 2 * np.pi / m
    v = np.stack([r[:, None] * np.sin(a)[:, None] * np.cos(b), -r[:, None] * np.cos(a)[:, None] * np.ones(m), r[:, None] * np.sin(a)[:, None] * np.sin(b)], 2).reshape(-1, 3); i = np.arange((len(a) - 1) * m).reshape(-1, m); j = np.roll(i, -1, 1); return v, np.stack([i, i + m, j + m, j], 2).reshape(-1, 4)


def ball(c, r, F=None, n=9, m=14):
    a = np.linspace(.02, np.pi - .02, n); b = np.arange(m) * 2 * np.pi / m; v = np.stack([np.sin(a)[:, None] * np.cos(b), np.sin(a)[:, None] * np.sin(b), np.cos(a)[:, None] * np.ones(m)], 2).reshape(-1, 3) * r; v = v if F is None else v @ F; i = np.arange((n - 1) * m).reshape(-1, m); j = np.roll(i, -1, 1); return c + v, np.stack([i, i + m, j + m, j], 2).reshape(-1, 4)


def tubes(P, r, sides=3):
    """Hairs (n, k, 3) as thin tapering tubes; r: radius at every point (n, k)."""
    n, k = P.shape[:2]; t = np.gradient(P, axis=1); t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-12; up = np.where(np.abs(t[..., 2:]) > .9, V(0, 1, 0), V(0, 0, 1)); a = np.cross(t, up); a /= np.linalg.norm(a, axis=2, keepdims=True) + 1e-12; b = np.cross(t, a); q = np.arange(sides) * 2 * np.pi / sides
    v = P[:, :, None] + (a[:, :, None] * np.cos(q)[None, None, :, None] + b[:, :, None] * np.sin(q)[None, None, :, None]) * np.broadcast_to(r, (n, k))[:, :, None, None]; i = (np.arange(n)[:, None, None] * k + np.arange(k - 1)[None, :, None]) * sides + np.arange(sides)[None, None]; j = (np.arange(n)[:, None, None] * k + np.arange(k - 1)[None, :, None]) * sides + (np.arange(sides)[None, None] + 1) % sides
    return v.reshape(-1, 3), np.stack([i, i + sides, j + sides, j], 3).reshape(-1, 4), np.repeat(np.arange(n) * k * sides, k * sides)


_teeth = None
def teeth(s):
    """MakeHuman's teeth and gums (CC0), moved to where the edges of the upper ones show a little below a relaxed lip: vertices, quads, 1 for gum, bone of each half."""
    global _teeth
    if _teeth is None:
        path = os.path.join(DIR, "src", "teeth.json")
        if not os.path.exists(path):
            import io, tarfile
            from people_body import NPM, fetch
            with tarfile.open(fileobj=io.BytesIO(fetch(NPM))) as t: data = t.extractfile("package/public/data/proxies/teeth/Teeth_Base/Teeth_Base.json").read()
            os.makedirs(os.path.dirname(path), exist_ok=True); tmp = f"{path}.{os.getpid()}"; open(tmp, "wb").write(data); os.replace(tmp, path)
        d = json.load(open(path)); q = faces_v3(d["faces"])[0]; ref = np.array(d["ref_vIdxs"]).reshape(-1, 3); A = sp.coo_matrix((np.ones(q.size), (np.repeat(q[:, 0], q.shape[1]), q.ravel())), (len(ref),) * 2); _, l = connected_components(A, directed=False); _teeth = (ref, np.array(d["weights"], float).reshape(-1, 3), np.array(d["offsets"], float).reshape(-1, 3), q, l == np.bincount(l).argmax())
    ref, w, o, q, gum = _teeth; p = s.p; v = (p.v[ref] * w[:, :, None]).sum(1) + np.stack([o[:, 0], -o[:, 2], o[:, 1]], 1) * p.k; X = s.mm(v)
    front = X[~gum]; edge = np.percentile(front[(np.abs(front[:, 0]) < 9) & (front[:, 2] > front[:, 2].mean() + 1)][:, 2], 3); lift = s.look.get("teeth", 0.0); v = v + V(0, -3.6, s.lipline - 3.2 - edge + lift) * s.u / 1000; return v, q, gum[q[:, 0]]


n_rows = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)


def onto(s, X):
    """Nearest points on the refined skin with its normals."""
    t, b = nearest_on(X, s.x, s.T, .012); t = np.maximum(t, 0); q = s.T[t]; return (s.x[q] * b[:, :, None]).sum(1), n_rows((s.N[q] * b[:, :, None]).sum(1))


def lash_hairs(s, rng):
    """Upper lashes in uneven rows that lean together in small groups, short thin lower ones. Points (n, k, 3) and radii."""
    L = s.look; F = s.sex == "f"; out = []; M = mirror(); mm = s.u / 1000; full = L.get("lashes", 1.0 if F else .62)
    for sd, c in ((None, s.Es[0]), (M, s.Es[1])):
        sx = 1 if sd is None else -1; ring = lambda k: s.v0[EYE[k] if sd is None else sd[EYE[k]]]; k = np.arange(28); tt = ((k - 22) % 28) / 14; o = np.argsort(tt); tk = np.r_[tt[o], 2.0]; row = lambda a, t: np.stack([np.interp(t, tk, np.r_[(ring(0) * (1 - a) + ring(1) * a)[o][:, j], (ring(0) * (1 - a) + ring(1) * a)[o][:1, j]]) for j in range(3)], 1)
        for up, n, ln, rad in ((True, int(70 + 55 * full), 7.0 + 1.6 * full if F else 6.4, .060 if F else .050), (False, int(26 + 26 * full), 3.6 if F else 3.0, .026)):
            t = np.sort(rng.uniform(.10, 1.0, n)) if up else np.sort(rng.uniform(1.10, 1.84, n)); a = rng.uniform(.25, 1.0, n) if up else rng.uniform(.2, .8, n); R, N = onto(s, np.concatenate([row(a_, np.array([t_])) for a_, t_ in zip(a, t)])); w = t if up else 2 - t; f = n_rows((R - c) * V(1, 1, 0)); f = n_rows(f * .55 + V(0, -.45, 0)); e = V(sx, 0, 0)
            f = n_rows(f + e * ((w - .42) * (.95 if up else .7))[:, None] + rng.normal(0, .07, (n, 3))); l = ln * np.interp(w, [0, .15, .5, .82, 1], [.45, .7, .95, 1.05, .8]) * rng.uniform(.72, 1.12, n) * mm; K = 7; u = np.linspace(0, 1, K); curl = L.get("curl", 1.0 if F else .55)
            a0, a1 = (rng.normal(-14, 5, n), rng.normal(16 + 46 * curl, 7, n)) if up else (rng.normal(-52, 7, n), rng.normal(-8, 9, n)); an = np.radians(a0[:, None] + (a1 - a0)[:, None] * u[None, :-1] ** .85); st = (f[:, None] * np.cos(an)[..., None] + V(0, 0, 1) * np.sin(an)[..., None]) * (l / (K - 1))[:, None, None]; P = np.concatenate([R[:, None], R[:, None] + np.cumsum(st, 1)], 1)
            g = np.round(t * (17 if up else 9) + rng.normal(0, .25, n)); tip = np.stack([P[g == q].mean(0) for q in g]); P = P + (tip - P) * (.42 * u ** 1.6)[None, :, None] * (.6 + .6 * rng.random((n, 1, 1))) * u[None, :, None] ** .5; out.append((P, rad * mm * np.interp(u, [0, .55, 1], [1, .85, .18])[None] * rng.uniform(.8, 1.15, (n, 1))))
    return out


def brow_curve(L, F):
    """Middle line and breadth of a brow in millimetres, seen from the front, from its inner end (0) to its tail (1)."""
    b = L.get("browform", {}); t = np.linspace(0, 1, 9); y = b.get("y", 16.5 if F else 14.8); lift = b.get("lift", 2.2 if F else .9); arch = b.get("arch", 2.2 if F else 1.6); pk = b.get("peak", .62); x = np.interp(t, [0, 1], [b.get("inner", 11.5 if F else 10.0), b.get("outer", 51.5 if F else 52.5)])
    z = y + lift * t + arch * np.interp(t, [0, pk, 1], [0, 1, -.9]); z = np.poly1d(np.polyfit(t, z, 4))(t); w = b.get("wide", 1.0) * (9.2 if F else 9.6) * np.interp(t, [0, .10, .30, .60, .85, 1], [.66, .90, 1, .84, .50, .18]); return t, x, z, w


def brow_hairs(s, rng):
    """Hundreds of short hairs: upright at the inner end, then lying outwards, those of the upper and the lower edge leaning towards the middle line."""
    L = s.look; F = s.sex == "f"; mm = s.u / 1000; out = []; dense = L.get("browfull", 1.0); n0 = int((500 if F else 600) * dense); t_, x_, z_, w_ = brow_curve(L, F); odd = L.get("browodd", .5) * rng.normal(0, 1, (2, 3))
    X0 = s.mm(s.x); f = np.where((s.N[:, 1] < -.1) & (s.er > 5) & (np.abs(X0[:, 2] - 15) < 25) & (X0[:, 1] < 30))[0]; tr = cKDTree(s.x[f][:, [0, 2]])
    for sx, od in ((1, odd[0]), (-1, odd[1])):
        n = n0 * 4; t = rng.random(n) ** .92; v = rng.normal(0, .46, n); k = (np.abs(v) < 1.15) & (rng.random(n) < np.interp(t, [0, .06, .2, .65, .9, 1], [.25, .6, 1, 1, .85, .5])); t, v = t[k][:n0], v[k][:n0]; gap = noise(np.stack([t * 40, v * 3, 0 * t + sx * 9], 1), 5.0, L["seed"] + 50, 2); k = rng.random(len(t)) > .75 * ss(.25, .75, gap); t, v = t[k], v[k]; n = len(t)
        X = np.interp(t, t_, x_) + od[0] * .5; Z = np.interp(t, t_, z_) + od[1] * .6 + od[2] * .5 * t + v * np.interp(t, t_, w_) * .5; sl = np.interp(t, (t_[1:] + t_[:-1]) / 2, np.degrees(np.arctan2(np.diff(z_), np.diff(x_)))); q = np.stack([X * sx, 0 * X, Z], 1) * mm + s.E; q[:, 1] = s.x[f][tr.query(q[:, [0, 2]])[1], 1]; R, N = onto(s, q)
        an = sl + np.interp(t, [0, .10, .28, .55, .8, 1], [68, 52, 30, 14, 4, 0]) - v * np.interp(t, [0, .25, 1], [6, 20, 16]) + rng.normal(0, 9, n); an = np.radians(an); d = np.stack([np.cos(an) * sx, 0 * an, np.sin(an)], 1); d = n_rows(d - (d * N).sum(1, keepdims=True) * N); l = (L.get("browlong", 1.0) * (7.2 if F else 8.6) * np.interp(t, [0, .2, .6, 1], [.72, 1, .92, .70]) * rng.uniform(.62, 1.15, n)) * mm; K = 5; u = np.linspace(0, 1, K); bend = np.cross(N, d) * (rng.normal(.10, .12, n) * -sx)[:, None]
        P = R[:, None] + d[:, None] * (l[:, None] * u)[..., None] + bend[:, None] * (l[:, None] * u ** 2)[..., None] + N[:, None] * (.00006 + .16 * l[:, None] * np.sin(np.pi * np.minimum(u, .8)) * rng.uniform(.5, 1.2, (n, 1)))[..., None]
        h = onto(s, P.reshape(-1, 3)); P = P + (h[1] * np.maximum(.00012 - ((P.reshape(-1, 3) - h[0]) * h[1]).sum(1), 0)[:, None]).reshape(P.shape); out.append((P, (L.get("browthick", 1.0) * (.034 if F else .040) * mm) * np.interp(u, [0, .5, 1], [1, .85, .22])[None] * rng.uniform(.65, 1.2, (n, 1))))
    return out


def brow_shade(s, P):
    """How much the roots of the brows darken the skin at points P (millimetres)."""
    F = s.sex == "f"; t_, x_, z_, w_ = brow_curve(s.look, F); ax = np.abs(P[:, 0]); v = (P[:, 2] - np.interp(ax, x_, z_)) / (np.interp(ax, x_, w_) * .5); return np.exp(-(v / .85) ** 2) * ss(x_[0] - 1.5, x_[0] + 4, ax) * ss(x_[-1] + 1, x_[-1] - 7, ax) * (P[:, 1] < 30) * s.look.get("browfull", 1.0)


# ---- materials
def _nodes(name): from people_scene import Nodes; return Nodes(name)
rgba = lambda c: (*[float(x) for x in c], 1.0)


def _image(path, data=False):
    import bpy
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; return im


def skin_material(name, maps, u=1.0, tone="#a87c5e", oil=1.0):
    """Painted colour and relief; light goes one to three millimetres under the surface, a thin oily film shines on forehead and nose."""
    n = _nodes(name); uf, ur = n("UVMap", uv_map="face"), n("UVMap", uv_map="round"); q = n("SeparateXYZ", put={0: uf}).node; mask = 1.0
    for k in (0, 1): mask = n.math("MULTIPLY", mask, n.math("MULTIPLY", n.ramp(q.outputs[k], .012, .06), n.ramp(q.outputs[k], .988, .94)))
    tex = lambda path, uv, data=False: n("TexImage", put={0: uv}, image=_image(path, data), interpolation="Cubic", extension="EXTEND"); c = n.mix(mask, tex(maps[1][0], ur), tex(maps[0][0], uf)); d = n("SeparateColor", put={0: n.mix(mask, tex(maps[1][1], ur, True), tex(maps[0][1], uf, True))}).node; h, r, thin = d.outputs[0], d.outputs[1], d.outputs[2]
    lum = float(lin(tone) @ V(.2126, .7152, .0722)); bump_ = n("Bump", put={"Strength": 1.0, "Distance": 2 * HIGH * u / 1000, "Height": h}); shine = n.math("MULTIPLY", n.ramp(r, .46, .30), .25 * oil)
    return n.end(n("BsdfPrincipled", put={"Base Color": c, "Roughness": r, "IOR": 1.42, "Subsurface Weight": 1.0, "Subsurface Radius": (1.0, .38, .20), "Subsurface Scale": .0016 + .0022 * min(1, lum / .45), "Normal": bump_, "Coat Weight": shine, "Coat Roughness": .24, "Coat IOR": 1.40, "Coat Normal": bump_, "Sheen Weight": .06, "Sheen Roughness": .35, "Sheen Tint": (1, .90, .80, 1)}, subsurface_method="RANDOM_WALK_SKIN"))


def eye_material(name, path):
    n = _nodes(name); c = n("TexImage", put={0: n("UVMap", uv_map="UVMap")}, image=_image(path), interpolation="Cubic", extension="EXTEND"); return n.end(n("BsdfPrincipled", put={"Base Color": c, "Roughness": .5, "Specular IOR Level": .15, "Subsurface Weight": .25, "Subsurface Radius": (1.0, .5, .35), "Subsurface Scale": .0012}))


def film_material(name, veil=.95, rough=.045):
    """Tears and cornea: light passes straight through, sun and sky mirror in the outer side."""
    n = _nodes(name); f = n.math("MULTIPLY", n("Fresnel", put={"IOR": 1.50}), veil); f = n.math("MULTIPLY", f, n.math("SUBTRACT", 1.0, n("NewGeometry", 6))); return n.end(n("MixShader", put={0: f, 1: n("BsdfTransparent"), 2: n("BsdfAnisotropic", put={"Roughness": rough})}))


def wet_material(name, colour="#a9736a"):
    n = _nodes(name); return n.end(n("BsdfPrincipled", put={"Base Color": rgba(lin(colour)), "Roughness": .16, "IOR": 1.36, "Subsurface Weight": .8, "Subsurface Radius": (1.0, .35, .2), "Subsurface Scale": .0012}))


def tooth_material(name, colour):
    n = _nodes(name); return n.end(n("BsdfPrincipled", put={"Base Color": rgba(lin(colour)), "Roughness": .17, "IOR": 1.55, "Subsurface Weight": .6, "Subsurface Radius": (1.0, .8, .6), "Subsurface Scale": .0008}))


def fuzz_material(name, colour, rough=.42):
    """Brows and lashes: every hair has its own brightness."""
    n = _nodes(name); c = rgba(lin(colour)); k = n("NewGeometry", 8); return n.end(n("BsdfPrincipled", put={"Base Color": n.mix(k, n.mul(c, (.45, .42, .40)), n.mul(c, (1.7, 1.75, 1.8))), "Roughness": rough, "Specular IOR Level": .55, "Sheen Weight": .1}))


# ---- assembly
def refined_weights(s):
    r = s.p.rig; nb = len(r.order); n = len(r.wi); W = sp.csr_matrix((r.ww.ravel(), (np.repeat(np.arange(n), r.wi.shape[1]), r.wi.ravel())), (n, nb)); W = np.asarray((s.S @ W).todense()); i = np.argsort(-W, 1)[:, :5]; w = np.take_along_axis(W, i, 1); return i, w / w.sum(1, keepdims=True)


def posed(s, m):
    """Refined skin at one moment: expression and lids act on the coarse mesh, the finer forms ride on it."""
    if not hasattr(s, "wi"): s.wi, s.ww = refined_weights(s)
    r = getattr(m, "r", None); r = s.p.v if r is None else r; return s.p.rig.skin(s.S @ (r + (s.v0 - s.p.v)) + s.d, m.G, s.wi, s.ww)


def head(D, moments, root, name, seconds=None, fine=1.0, px=None):
    """Skin of head and neck, eyes, lashes and brows of one person as Blender objects, hanging on `root`. Hair comes from hair()."""
    import bpy
    import people_scene as S
    from people_look import Bind
    p = D.p; look = D.look; s = Head(p, look); D.headmesh = s; rng = np.random.default_rng(look["seed"] + 5); m0 = moments[0]; made = []; frames = seconds * S.FPS if seconds else 0; px = px or (2048 if fine >= 1 else 1024); k = look["id"]
    def mat(nm, make): key = f"{nm}_{k}"; return bpy.data.materials.get(key) or make(key)
    def add(o, at): o.parent = root; made.append(o); (S.keys(o, [at(m) for m in moments], frames) if seconds else None); return o
    lining = mat("mouth", lambda q: wet_material(q, "#6d2f2b")); open_ = look.get("part", 0) or seconds and any("mouth" in k for k in D.face)
    maps = pictures(s, px, scalp_shade(s, D.scalp) if hasattr(D, "scalp") else None); f, r = s.maps(); at = lambda m: posed(s, m); sk = mat("face", lambda q: skin_material(q, maps, s.u, look["tone"], look.get("oil", 1.0))); o = add(S.mesh(name + "_face", at(m0), [s.Q], [sk, lining], s.inside.astype(int), layers={"face": f.reshape(-1, 2), "round": r.reshape(-1, 2)}), at)
    if fine >= 1: md = o.modifiers.new("smooth", "SUBSURF"); md.levels = md.render_levels = 1; md.uv_smooth = "PRESERVE_BOUNDARIES"
    # eyes: ball, tear film with cornea, the pink corner, the wet line along the lower lid
    V_, F_, M_, U_, o_ = [], [], [], [], 0; ratio = IRIS * s.u / s.R; ev, ef, _ = eyeball(s.R, s.u); sv, sf = eyeshell(s.R, s.u); gaze = look.get("gaze", (0, 0)); parts = []
    for i, e in enumerate(s.Es):
        G = rot("z", gaze[0] - (1.2 if i == 0 else -1.2) * look.get("near", 1.0)) @ rot("x", -gaze[1]); parts += [("eye", e, ev @ G.T, ef, .5 + .5 * np.stack([ev[:, 0], ev[:, 2]], 1) / s.R), ("film", e, sv @ G.T, sf, None)]
    M = mirror(); mm = s.u / 1000
    for sd, e in ((None, s.Es[0]), (M, s.Es[1])):
        q = s.v0[EYE[0][19:27] if sd is None else sd[EYE[0][19:27]]]; c = q.mean(0) + V((1 if sd is None else -1) * -.1, 2.0, -.2) * mm; b, bf = ball(V(0, 0, 0), V(1.9, 2.0, 1.25) * mm); b = b + n_rows(b) * (.18 * mm * noise(b / mm, 1.1, 3))[:, None]; parts.append(("wet", c, b, bf, None))
    for nm, c, v, f_, uv in parts: V_.append(v + c); F_.append(f_ + o_); o_ += len(v); M_.append(np.full(len(f_), ("eye", "film", "wet").index(nm))); U_.append(np.zeros((len(f_), 4, 2)) if uv is None else uv[f_])
    if open_: v, f_, g_ = teeth(s); V_.append(v); F_.append(f_ + o_); o_ += len(v); M_.append(np.where(g_, 4, 3)); U_.append(np.zeros((len(f_), 4, 2)))
    X = np.concatenate(V_); at = lambda m: p.rig.at(m.G, "head", X); path = eye_picture(look, ratio, 1024 if fine >= 1 else 512); add(S.mesh(name + "_eyes", at(m0), [np.concatenate(F_)], [mat("iris", lambda q: eye_material(q, path)), mat("film", film_material), mat("caruncle", wet_material), mat("teeth", lambda q: tooth_material(q, look.get("enamel", "#fbf4e4"))), mat("gum", lambda q: wet_material(q, "#a2544f"))], np.concatenate(M_), np.concatenate(U_)), at)
    # lashes, brows and the wet line follow the skin
    V_, F_, M_, R_, o_ = [], [], [], [], 0; sides = 3
    for idx, sets in ((0, lash_hairs(s, rng)), (1, brow_hairs(s, rng))):
        for P, rad in sets: v, f_, rt = tubes(P, rad, sides); V_.append(v); F_.append(f_ + o_); R_.append(rt + o_); o_ += len(v); M_.append(np.full(len(f_), idx))
    for sd, e in ((None, s.Es[0]), (M, s.Es[1])):
        ring = EYE[0][9:21] if sd is None else sd[EYE[0][9:21]]; q = s.v0[ring]; l = np.linalg.norm(q - e, axis=1, keepdims=True); q = e + (q - e) / l * (s.R + .00012 * s.u) + V(0, 0, .00010 * s.u); t = np.linspace(0, len(q) - 1, 40); q = np.stack([np.interp(t, np.arange(len(q)), q[:, j]) for j in range(3)], 1); q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; v, f_, rt = tubes(q[None], .00026 * s.u * np.sin(np.pi * np.linspace(.03, .97, 40)) ** .5, 6); V_.append(v); F_.append(f_ + o_); R_.append(np.arange(len(v)) + o_); o_ += len(v); M_.append(np.full(len(f_), 2))
    X = np.concatenate(V_); lids = Bind(X, s.x, s.T, np.concatenate(R_)); at2 = lambda m: lids.at(posed(s, m)); brow = look.get("browcolour", "#241a14"); add(S.mesh(name + "_fuzz", at2(m0), [np.concatenate(F_)], [mat("lashes", lambda q: fuzz_material(q, "#0c0908", .35)), mat("brows", lambda q: fuzz_material(q, brow)), mat("film", film_material)], np.concatenate(M_)), at2)
    return made


# ---- hair
def scalp_shade(s, scalp):
    """Extra darkness of the skin between the roots of the hair, as a function of places in millimetres."""
    L = s.look; F = s.sex == "f"
    def f(P):
        X = P * s.u / 1000 + s.E; d = scalp.inside(X); edge = .9 * ss(-.010, -.001, d) if L.get("page") and F else 0          # on the page the first row of locks leaves gaps
        if F: st = STYLES[L["hair"]]; y = X[:, 1] - s.E[1]; q = np.abs(X[:, 0] - s.E[0] - part_line(st, y)) + (y > .10) * 9; return edge + 1.25 * ss(-.001, .011, d) * (1 - .42 * np.exp(-(q / .0011) ** 2) * (st.get("tie") is None)) + .10 * ss(-.006, .0, d)
        if L.get("page"):                                   # a barber's fade: as dark as the hair where the cap of the page ends, stubble further down, bare skin only at the lowest edge
            z = scalp.polar(X)[1]; lo, hi = CUTS[L["hair"]]["fade"]; q = shade_m(scalp, L["hair"], X); t = ss(-.004, .020, d) * np.clip((z - (lo - .32)) / max(hi - .10 - (lo - .32), .1), 0, 1); return 4.6 * np.maximum(t ** 1.7, ss(.30, .56, q)) * (1 + .35 * noise(P, 1.1, 5) * (1 - t)) + .08 * ss(-.005, 0, d)
        return 1.45 * shade_m(scalp, L["hair"], X) * (1 + .45 * noise(P, .9, 5)) + .06 * ss(-.005, 0, d)
    return f


def facial(s, a, rng, fine):
    """Moustache, chin tuft and stubble as single short hairs, for men whose `beard` is above .6."""
    L = s.look; b = L.get("beard", 0); rad = .000036 / fine ** .5
    if b <= .6: return []
    P = s.mm(s.x); T = s.T; c = P[T].mean(1); ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); sub, cor, low, seam = s.at(343)[2], s.at(10405), s.at(747)[2], s.at(520)[2]; ax, z = np.abs(c[:, 0]), c[:, 2]; mr = s.mr[T].min(1); fr = (c[:, 1] < 25) & ~s.inside[np.arange(len(T)) % len(s.Q)]
    mou = fr * ss(sub + 1, sub - 3, z) * (mr > 6.2) * (z > cor[2] - 5) * ss(cor[0] + 6, cor[0] - 1, ax) * (.45 + .55 * ss(1, 6, ax)); chin = fr * (mr > 6.3) * np.exp(-(ax / 16) ** 4) * ss(seam - 9, seam - 15, z) * ss(low - 8, low, z); jaw = fr * ss(cor[2] + 2, cor[2] - 14, z) * ss(low - 14, low - 2, z) * ss(22, 36, ax) * L.get("jawbeard", .35); out = []
    for w, n, l in ((mou, 700 * b * (1 + L.get("moustache", 0)), 1.2 + 3.4 * L.get("moustache", .25)), (chin, 520 * b, .6 + 2.2 * max(0, b - .9)), (jaw, 900 * b * L.get("jawbeard", .35), .7)):
        if w.sum() <= 0: continue
        t = rng.choice(len(T), int(n * fine), p=w * ar / (w * ar).sum()); r = np.sqrt(rng.random(len(t))); q = rng.random(len(t)); W = np.stack([1 - r, r * (1 - q), r * q], 1); X = (s.x[T[t]] * W[:, :, None]).sum(1); N = n_rows((s.N[T[t]] * W[:, :, None]).sum(1)); d = np.stack([np.sign(X[:, 0] - s.E[0]) * .45, 0 * r, -1 + 0 * r], 1) + rng.normal(0, .28, (len(t), 3)); d = n_rows(d - (d * N).sum(1, keepdims=True) * N); u = np.linspace(0, 1, 4)[None, :, None]; ln = (l * rng.uniform(.4, 1.1, len(t)) * s.u / 1000)[:, None, None]; out.append((X[:, None] + d[:, None] * ln * u + N[:, None] * ln * (.30 * u * (1.3 - u)) - a, np.full(len(t), rad)))
    return out


def curves(name, strands, mat, parent):
    """strands: list of (points (n, k, 3), radius of every hair)."""
    import bpy
    c = bpy.data.hair_curves.new(name); c.add_curves([int(k) for k in np.concatenate([np.full(len(P), P.shape[1]) for P, _ in strands])]); c.position_data.foreach_set("vector", np.concatenate([P.reshape(-1, 3) for P, _ in strands]).astype("f4").ravel()); taper = lambda k: np.interp(np.linspace(0, 1, k), [0, .06, .55, 1], [.8, 1, .95, .35])
    a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", np.concatenate([(np.broadcast_to(np.asarray(r, float).reshape(-1, 1), (len(P), 1)) * taper(P.shape[1])).ravel() for P, r in strands]).astype("f4")); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.parent = parent; return o


def hanging(p, look, rng):
    """Guides for a woman's hair in the rest pose: (scalp, guides from root to tip, those that hang, function that adds them to the cloth solver)."""
    s = Scalp(p); st = STYLES[look["hair"]]; M_, T_ = p.dummy(); b = M_ @ p.v; low = b[:, 2] < s.E[2] - .10; G, on, _ = guides_f(s, look["hair"], rng, body=(b[low], vnormals(b, T_)[low]))
    if st.get("bun"): return s, G, None, None
    if st.get("tie") is not None:                           # a tied tail hangs from the ribbon, its root ring is held by the head
        T = knot(s, st); m = 40; a = rng.random(m) * 2 * np.pi; r = .010 * np.sqrt(rng.random(m)); u = np.linspace(0, 1, 18); high = float(ss(-.02, .03, st["tie"])); fan = 1 + (.4 if st.get("plait") else 1.4) * np.sin(np.pi * np.minimum(u * 1.3, 1)); H = np.zeros((m, 18, 3)); H[:, :, 0] = T[0] + (r * np.cos(a))[:, None] * fan
        H[:, :, 2] = T[2] + (r * np.sin(a))[:, None] * (1 - u) + .018 * high * np.sin(np.pi * np.minimum(u * 3, 1)) - st["length"] * np.maximum(u - .08 * high, 0); H[:, :, 1] = T[1] + (.012 + .030 * high) * np.sin(np.pi / 2 * np.minimum(u * 5, 1)) + (r * np.sin(a))[:, None] * fan * .6; hang, first = H, np.full(m, 2)
        tr = cKDTree(b[low]); nb = vnormals(b, T_)[low]                                     # a low tail starts outside neck and back
        for _ in range(4): q = hang.reshape(-1, 3); d, j = tr.query(q); h = ((q - b[low][j]) * nb[j]).sum(1); hang = (q + nb[j] * (np.maximum(.016 - h, 0) * (d < .08))[:, None]).reshape(m, 18, 3)
    else: hang, first = G, on
    def add(D):
        c = D.C; h, q = hang.shape[:2]; o = c.points("hair", hang.reshape(-1, 3), np.stack([np.repeat(np.arange(h) * 9., q), np.tile(np.arange(q) * 9., h)], 1), 0, 9.0, 4e-6, .0045); i = o + (np.arange(h)[:, None] * q + np.arange(q - 1)[None]).ravel(); l = np.linalg.norm(hang[:, 1:] - hang[:, :-1], axis=2).ravel(); c.E += [(int(a), int(a) + 1) for a in i]; c.L += l.tolist(); c.Ea += [1e-9] * len(i)
        for a in range(h):
            for b in range(max(0, first[a] - 2), q - 2): c.link(o + a * q + b, o + a * q + b + 2, np.linalg.norm(hang[a, b + 2] - hang[a, b]), 1.2e-3)
        for b in range(4, q, 2):                            # neighbours drift apart only slowly, so the hair moves in sheets
            d, j = cKDTree(hang[:, b]).query(hang[:, b], 4)
            for a in range(h):
                for e in range(1, 4):
                    if d[a, e] < .03 and b >= first[a]: c.link(o + a * q + b, o + j[a, e] * q + b, d[a, e], 2.5e-2)
        def pin(D): idx = np.concatenate([o + a * q + np.arange(max(2, min(first[a], q))) for a in range(h)]); D.C.pin(idx, D.rest, D.T)
        return dict(pin=pin, shape=(h, q))
    return s, G, hang, add


def hair(D, moments, hd, name, seconds=None, fine=1.0):
    """Hair of the head. What lies on it is fixed to the head, what hangs follows the guides that the cloth solver moves."""
    import bpy
    import people_scene as S
    p, s, look = D.p, D.scalp, D.look; rng = np.random.default_rng(look["seed"] + 9); r = p.rig; h = r.ix["head"]; a = r.bn["head"][0]; made = []; frames = seconds * S.FPS if seconds else 0; key = f"strands_{look['id']}"; mat = bpy.data.materials.get(key) or hair_material(key, look)
    def add(o): made.append(o); return o
    if p.sex == "m": add(curves(name + "_hair", [(x - a, t) for x, t in cut_m(s, look, rng, fine)] + (facial(D.headmesh, a, rng, fine) if hasattr(D, "headmesh") else []), mat, hd)); return made
    st = STYLES[look["hair"]]; tie = st.get("tie") is not None
    if D.hair: shape = D.hair["shape"]; loc = lambda m: (lambda q: q if tie else clear_face(s, q.reshape(*shape, 3), a, st["part"]).reshape(-1, 3))((m.x[D.C.parts["hair"]] - m.G[1][h]) @ m.G[0][h]); G0 = loc(moments[0]).reshape(*shape, 3)
    else: G0 = None
    P, idx, w, rad, fixed = hair_f(s, look, D.guides, G0, a, rng, fine)
    if P is not None: ob = add(curves(name + "_hair", [(P, rad)], mat, hd))
    if fixed: add(curves(name + "_fixed", fixed, mat, hd))
    if tie and not st.get("bun"): v, f = tie_ring(knot(s, st) + V(0, .010, 0) - a); o = add(S.mesh(name + "_tie", v, [f], [S.material("navy", look)])); o.parent = hd
    if seconds and G0 is not None: gd = S.mesh(name + "_guides", G0.reshape(-1, 3), [np.stack([np.arange(shape[0] * shape[1] - 1)] * 2 + [np.arange(1, shape[0] * shape[1])], 1)[:1]]); S.attribute(gd, "rest", "FLOAT_VECTOR", G0.reshape(-1, 3)); S.keys(gd, [loc(m) for m in moments], frames); gd.parent = hd; gd.hide_render = True; add(gd); S.follow_guides(ob, gd, np.broadcast_to(idx, (*P.shape[:2], 3)).reshape(-1, 3), np.repeat(w, P.shape[1], 0), G0)
    return made


def tie_ring(c, r=.0125, t=.0045):
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False); b = np.linspace(0, 2 * np.pi, 8, endpoint=False); v = np.array([(c[0] + (r + t * math.cos(y)) * math.cos(x), c[1] + t * 1.6 * math.sin(y), c[2] + (r + t * math.cos(y)) * math.sin(x)) for x in a for y in b]); i = np.arange(160).reshape(20, 8); j = np.roll(i, -1, 0); return v, np.stack([i, np.roll(i, -1, 1), np.roll(j, -1, 1), j], 2).reshape(-1, 4)


def hair_material(name, L):
    """Brown-black hair: every strand has its own pigment, the tips are a little lighter where the sun has been."""
    n = _nodes(name); i = n("HairInfo", 1); tip = n.ramp(i, .35, 1.0); mel = L.get("melanin", .90) - .03; m = n.math("SUBTRACT", mel, n.math("MULTIPLY", tip, L.get("tips", .05))); g = L.get("grey", 0.0); m = n.math("MULTIPLY", m, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.math("LESS_THAN", n("HairInfo", 5), g), .93))) if g else m
    return n.end(n("BsdfHairPrincipled", put={"Melanin": m, "Melanin Redness": L.get("redness", .45) * .7, "Roughness": L.get("hairrough", .36), "Radial Roughness": .42, "Random Color": .22, "Random Roughness": .35, "IOR": 1.55, "Coat": .0}, model="CHIANG", parametrization="MELANIN"))


# ---- the same heads for the page
def strand_picture(px=512):
    """Strands with alpha, shared by everybody; the colour of a person comes from the vertices. Eight lanes, roots at the top: 0 to 3 a closed sheet that frays at its end, 4 to 7 locks that thin out at the sides and the tip."""
    k = 2; N = px * k; rng = np.random.default_rng(3); A = np.zeros((N, N), np.float32); C = np.zeros((N, N), np.float32); w = N // 8
    def strand(x0, x1, x2, end, g, width, start=0.0):
        t = np.arange(int(N * start), int(N * end)) / N; q = t / max(end, 1e-6); x = x0 + (x1 - x0) * q + (x2 - x1) * q ** 2 + 1.2 * k * np.sin(q * rng.uniform(4, 11) + rng.random() * 6); j = np.arange(len(t)) + int(N * start); a = np.interp(q, [0, .85, 1], [1, 1, .3])
        for o in range(width): i = np.clip((x + o).astype(int), 0, N - 1); A[j, i] = np.maximum(A[j, i], a); C[j, i] = g * (.92 + .16 * np.sin(t * 23 + g * 40))
    for _ in range(1700): u = rng.random() * w * 4; strand(u, u + rng.normal(0, 6), u + rng.normal(0, 12), 1 - .26 * rng.random() ** 1.6, .74 + .42 * rng.random() ** 1.5, int(rng.integers(2, 5)))
    for l in range(4, 8):
        n = (230, 200, 170, 140)[l - 4]
        for _ in range(n): c = np.clip(rng.normal(.5, .19), .04, .96); strand(w * (l + c), w * (l + np.clip(c + rng.normal(0, .05), .03, .97)), w * (l + np.clip(.5 + (c - .5) * .55 + rng.normal(0, .10), .03, .97)), 1 - .24 * rng.random() ** 1.8 - .30 * abs(c - .5), .74 + .42 * rng.random() ** 1.5, int(rng.integers(2, 4)), .085 * rng.random() ** .8)
    for l in range(4, 8):                                  # a closed core, or the locks become chains of dots from ten metres on
        v_, u_ = np.mgrid[0:N, 0:w] / np.array([N, w]).reshape(2, 1, 1); half = (.36, .33, .29, .25)[l - 4] * np.interp(v_, [0, .10, .55, .80, .86], [.35, 1, .85, .40, 0]); m_ = np.abs(u_ - .5) < half; A[:, w * l:w * (l + 1)][m_] = 1
    A[:int(N * .80), :w * 4] = np.maximum(A[:int(N * .80), :w * 4], np.where(C[:int(N * .80), :w * 4] > 0, 1, .999)); C = np.where(C > 0, C, .60); im = np.dstack([C * .8, C * .8, C * .8, A]).clip(0, 1); im = np.stack([np.asarray(Image.fromarray(im[..., j]).resize((px, px), Image.BOX)) for j in range(4)], 2); return Image.fromarray((im * 255).astype(np.uint8), "RGBA")


def page_picture(s, scalp, px):
    """Skin with painted brows and lashes; in the strip above it both eyes, the lining of the mouth, teeth and a white field. Returns colour, normal and roughness."""
    k = 2 if px < 800 else 1; N = px * k; val, hit = s.field(2, N, N); s.look["holes"] = .15; s.look["page"] = 1; s.look["liner"] = s.look.get("liner", s.look.get("makeup", 0) * .8) + (.55 if s.sex == "f" else .25); s.look["pores"] = s.look.get("pores", 1.0) * (.25 if px < 800 else .6); c, d = paint(s, val, scalp_shade(s, scalp)); a, h, r = np.zeros((N, N, 3), np.float32), np.zeros((N, N), np.float32), np.full((N, N), .5, np.float32); a[hit] = c; h[hit] = d[:, 0]; r[hit] = d[:, 1]; fl = s.flat(); TU = np.r_[fl[:, [0, 1, 2]], fl[:, [0, 2, 3]]]; rng = np.random.default_rng(s.look["seed"] + 5); q = 2 if k == 2 else 3; lay = {}
    from PIL import ImageDraw
    for nm, sets, wd in (("brow", brow_hairs(s, rng), 3), ("lash", [z for z in lash_hairs(s, rng)[::2]], 1)):
        im = Image.new("L", (N * q, N * q), 0); dr = ImageDraw.Draw(im)
        for P, _ in sets:
            P = P[:, :4 if nm == "brow" else 2]; t, b = nearest_on(P.reshape(-1, 3), s.x, s.T, .02); u = (TU[np.maximum(t, 0)] * b[:, :, None]).sum(1).reshape(*P.shape[:2], 2)
            for z in u:
                if np.ptp(z, 0).max() < .05: dr.line([(float(x) * N * q, (1 - float(y)) * N * q) for x, y in z], fill=230, width=wd)
        lay[nm] = np.asarray(im.resize((N, N), Image.BOX), np.float32)[..., None] / 255
    a = a * (1 - .9 * lay["brow"]) + lin(s.look.get("browcolour", "#2b1f18")) * .5 * lay["brow"]; a = a * (1 - .85 * lay["lash"]) + V(.012, .009, .008) * .85 * lay["lash"]; a, h, r = flood(a, hit), flood(h, hit), flood(r, hit)
    yy, xx = np.nonzero(~hit); u, v = (xx + .5) / N, (1 - (yy + .5) / N) / STRIP; z = np.interp(v, [.006, .11, .92, .994], [-262, -128, 72, 116]); q = np.sign(u - .5) * (1 - (1 - np.clip(np.abs(u - .5) / .488, 0, 1)) ** (1 / 2.2)) * np.pi          # eyes in their openings, for heads far away that have no eyeballs
    for c in s.Es: c = s.mm(c[None])[0]; dx = (q - math.atan2(c[0], s.AXIS + 14)) * (s.AXIS + 16); dz = z - c[2]; k = (np.abs(dx) < 16) & (np.abs(dz) < 9); l = np.hypot(dx, dz)[k, None]; a[yy[k], xx[k]] = np.where(l < 2.2, V(.004, .003, .003), np.where(l < 5.7, lin(s.look.get("iris", "#4a2a17")) * .55, V(.40, .36, .33))) * (.45 + .55 * ss(4.5, 1.5, dz[k]))[:, None]
    e = int(N * (1 - STRIP)); ratio = 1.42 * IRIS * s.u / s.R; y, x = np.mgrid[0:e, 0:e]; X, Z = (x + .5) / e * 2 - 1, 1 - (y + .5) / e * 2; ey = np.asarray(Image.open(eye_picture(s.look, ratio, 512)).convert("RGB").resize((e, e), Image.LANCZOS), np.float32) / 255; ey = np.where((np.hypot(X, Z) < ratio)[..., None], ey, ey * V(.80, .79, .77)); ey = np.where(ey <= .04045, ey / 12.92, ((ey + .055) / 1.055) ** 2.4); ey = ey * (.30 + .70 * ss(.42, .05, Z))[..., None]; g = np.exp(-(np.hypot(X - .12, Z - .13) / .045) ** 2) + .25 * np.exp(-(np.hypot(X + .13, Z + .12) / .07) ** 2); ey = ey + (g * .45)[..., None]          # iris larger and white calmer than in nature: from 3 m on the page mixes them, and the eyes looked white
    ey = ey          # shade of the lid; sun and sky mirrored in the eye
    a[:e] = V(1, 1, 1); a[:e, :e] = ey; a[:e, e:2 * e] = lin("#4a1d1a"); a[:e, 2 * e:3 * e] = lin("#d9cfba") * (.75 + .25 * np.abs(np.cos(np.arange(e) / e * np.pi * 8)) ** .3)[None, :, None]; h[:e] = 0; r[:e] = .6; r[:e, :e] = .12; size = 2 * np.pi * 86 * .75 / N; dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * size); dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * size); n = np.dstack([-dx, -dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); to = lambda v, m: Image.fromarray((np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)).resize((px, px), Image.LANCZOS if m else Image.BOX); return to(srgb(a), 1), to(n * .5 + .5, 0), to(r, 0)


def hair_strands(D, m, look, fine):
    """The strands of the renders at one moment, in world space: list of arrays (n, k, 3); the flag says whether the first set hangs."""
    p, s = D.p, D.scalp; h = p.rig.ix["head"]; a = p.rig.bn["head"][0]; rng = np.random.default_rng(look["seed"] + 9); go = lambda X: (X @ m.G[0][h].T) + m.G[1][h]
    if p.sex == "m": q = cut_m(s, look, rng, fine); return [go(q[0][0] - a)], False
    st = STYLES[look["hair"]]; G0 = None
    if D.hair: q = (m.x[D.C.parts["hair"]] - m.G[1][h]) @ m.G[0][h]; G0 = q.reshape(*D.hair["shape"], 3); G0 = G0 if st.get("tie") is not None else clear_face(s, G0, a, st["part"])
    P, _, _, _, fixed = hair_f(s, look, D.guides, G0, a, rng, fine); return ([go(P)] if P is not None else []) + [go(f[0]) for f in fixed if len(f[0])], P is not None


def web(w, far=False):
    """Head for the page as people_web.Part objects; fills w.images["SKIN"], ["SKIN_N"], ["SKIN_R"] and ["HAIR"]. The picture of the skin holds eyes and mouth too."""
    import bpy
    from people_web import Part
    D, p, m = w.D, w.p, w.m; look = getattr(D, "look", None) or dict(w.c, id=w.kind); s = Head(p, look); D.headmesh = s; dense = w.dense >= .6; nb = len(w.bones); ix = w.ix; out = []; r = p.rig; hd = r.ix["head"]; a = r.bn["head"][0]; R, t0 = m.G[0][hd], m.G[1][hd]; go = lambda X: r.at(m.G, "head", X); full = lambda W: np.pad(W, ((0, 0), (0, nb - W.shape[1]))) if W.shape[1] < nb else W
    if "SKIN" not in w.images: w.images["SKIN"], w.images["SKIN_N"], w.images["SKIN_R"] = page_picture(s, D.scalp, 1024 if dense else 448); w.images["HAIR"] = strand_picture(1024 if dense else 512)
    # skin: weights of the body, then jaw and lids
    X = s.mm(s.x); W = np.asarray(s.S @ full(w.body_w())); W = np.maximum(W, 0); W /= W.sum(1, keepdims=True)
    for q in ("jaw", "eyelid_L", "eyelid_R"):
        if q in ix: W[:, ix["head"]] += W[:, ix[q]]; W[:, ix[q]] = 0
    k_ = np.where(s.ma < 19, s.ma, 38 - s.ma); seam = s.at(520)[2]; low = np.where(s.mr < 10, ss(9.3, 10.8, k_), ss(seam + 5, seam - 9, X[:, 2])) * ss(95, 25, X[:, 1]) * ss(s.at(747)[2] - 22, s.at(747)[2] - 2, X[:, 2]); t = ((s.ea - 22) % 28) / 14; lid = ss(6.2, 2.4, s.er) * ss(.0, .16, t) * ss(1.06, .88, t)
    for q, v in (("jaw", low), ("eyelid_L", lid * (X[:, 0] > 0)), ("eyelid_R", lid * (X[:, 0] < 0))):
        if q in ix: v = v * W[:, ix["head"]]; W[:, ix[q]] += v; W[:, ix["head"]] -= v
    x = posed(s, m); fl = s.flat(); under = D.scalp.inside(s.x) if p.sex == "f" else (shade_m(D.scalp, look["hair"], s.x) - .55) * .07; x = x - vnormals(x, s.T) * (.0035 * ss(.0, .007, under))[:, None]; under = under > .009; keep = ~s.inside & ~under[s.Q].all(1); Q, fl = s.Q[keep], fl[keep]; T = np.r_[Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]; U = np.r_[fl[:, [0, 1, 2]], fl[:, [0, 2, 3]]]; hidden = ss(.004, .02, D.scalp.inside(s.x)); care = np.clip(.25 + .75 * np.maximum(ss(9, 3, s.er), ss(9, 4, s.mr)) + .35 * ss(35, 5, X[:, 1]) * ss(s.at(747)[2] - 5, s.at(747)[2] + 5, X[:, 2]) - .25 * hidden, 0, .95); care = np.where((s.mr < 1.3) | (s.mr < 3.3) & (np.abs(k_ - 9.8) < 1.6), 1.0, care)
    e1 = np.abs(s.ea - np.round(s.ea)) < .02; e2 = e1 & (np.round(s.ea) % 2 == 0); up_ = (t > .05) & (t < .98); care = np.where((e1 & (s.er < .08) | e2 & up_ & ((np.abs(s.er - 1) < .08) | (np.abs(s.er - 2) < .08) | (np.abs(s.er - 3) < .08))), 1.0, care)          # enough points between edge and crease for the lid to stay round over the eye when it shuts
    col = np.ones((len(x), 3)); col[s.nostril()] = V(.50, .33, .28); col[(s.mr < .7) & (np.abs(k_ - 9.8) < 1.6)] = V(.42, .30, .27); out.append(far_skin(s, x, W, vnormals(x, s.T)) if far else thin(Part("SKIN", x, T, U, W, vnormals(x, s.T), col), 7600 if dense else 1720, care))
    ang = []                                                # how far the lids have to turn to shut these eyes, in degrees
    for c, sd in zip(s.Es, (1, -1)):
        d_ = s.x - c; e_ = np.where((s.er < .35) & (np.abs(d_[:, 0]) < .0035) & (d_[:, 0] * 0 == 0) & (np.linalg.norm(d_, axis=1) < .03))[0]; h_ = np.degrees(np.arctan2(d_[e_, 2], -d_[e_, 1]))
        if len(e_) > 1: ang.append(h_.max() - h_.min())
    w.lid = float(np.clip((max(ang) if ang else 30) + (3 if dense else 5), 24, 60))
    # eyes: a cap of the ball
    al = math.asin(IRIS * s.u / s.R); rings = np.array([.55, 1.0, 1.75, 3.1]) * al if not far else np.array([1.0, 2.9]) * al; mm_ = (20 if dense else 10) if not far else 5; b = np.arange(mm_) * 2 * np.pi / mm_; v = np.concatenate([V(0, -s.R - .0006, 0)[None]] + [np.stack([s.R * math.sin(q) * np.cos(b), np.full(mm_, -s.R * math.cos(q)), s.R * math.sin(q) * np.sin(b)], 1) for q in rings]); f = [(0, 1 + j, 1 + (j + 1) % mm_) for j in range(mm_)]
    for i in range(len(rings) - 1): f += [z for j in range(mm_) for z in ((1 + i * mm_ + j, 1 + (i + 1) * mm_ + j, 1 + (i + 1) * mm_ + (j + 1) % mm_), (1 + i * mm_ + j, 1 + (i + 1) * mm_ + (j + 1) % mm_, 1 + i * mm_ + (j + 1) % mm_))]
    f = np.array(f); e_ = 1 - STRIP; uv = np.stack([e_ * (.5 + .49 * v[:, 0] / s.R), 1 - e_ * (.5 - .49 * v[:, 2] / s.R)], 1); W0 = np.zeros((len(v), nb)); W0[:, ix["head"]] = 1; gz = look.get("gaze", (0, 0)); G = rot("z", gz[0]) @ rot("x", -gz[1])
    for c in s.Es if not far else (): out.append(Part("SKIN", go(c + (v if dense else v * .955) @ G.T), f, uv[f], W0, (v / np.linalg.norm(v, axis=1, keepdims=True)) @ R.T))
    if not far:                        # a row of teeth is one curved band here
        g = np.linspace(-1, 1, 15 if dense else 9); hw = 23 if look.get("part") else .58 * s.at(10405)[0]; q = np.stack([np.concatenate([g * hw, g * hw]), np.concatenate([-20.5 + 19 * g ** 2] * 2), np.concatenate([0 * g + s.lipline - 2.2 + 2.0 * g ** 2, 0 * g + s.lipline + 9 + 2 * g ** 2])], 1) * s.u / 1000 + s.E + V(0, -.001 if look.get("part") else .008, 0); n = len(g); f = np.array([z for i in range(n - 1) for z in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))]); uv = np.stack([e_ * (2.03 + .94 * np.tile((g + 1) / 2, 2)), np.r_[np.full(n, 1 - e_ * .9), np.full(n, 1 - e_ * .1)]], 1); Wt = np.zeros((2 * n, nb)); Wt[:, ix["head"]] = 1; out.append(Part("SKIN", go(q), f, uv[f], Wt, np.tile(V(0, -1, .1) @ R.T, (2 * n, 1)))); gl = np.r_[-1, g, 1]; end = np.r_[1, 0 * g, 1]; cy = s.at(10405)[1]; cx = np.where(end > 0, 1.08 * s.at(10405)[0], np.abs(gl) * 1.02 * s.at(10405)[0]) * np.sign(gl); back = -15.5 if look.get("part") else -7.5; z_ = 1 - .75 * gl ** 2
        ytop = np.where(end > 0, cy + 6.5, back + 19 * np.minimum((gl * 1.02 * s.at(10405)[0] / hw) ** 2, 1.5)); q2 = np.stack([np.r_[cx, cx * .96], np.r_[ytop, np.where(end > 0, cy + 11, ytop + 8)], np.r_[s.lipline + 9.8 + 0 * gl, s.lipline - 19 * z_ - 2 * gl ** 2]], 1) * s.u / 1000 + s.E; n2 = len(gl); fb = np.array([z for i in range(n2 - 1) for z in ((i, n2 + i + 1, i + 1), (i, n2 + i, n2 + i + 1))]); Wt = np.zeros((2 * n2, nb)); Wt[:n2, ix["head"]] = 1; Wt[n2:, ix.get("jaw", ix["head"])] = 1
        out.append(Part("SKIN", go(q2), fb, np.full((len(fb), 3, 2), 0.0) + V(1.5 * e_, 1 - .5 * e_), Wt, np.tile(V(0, -1, .1) @ R.T, (2 * n2, 1))))          # dark behind the teeth when the jaw drops; its ends come forward behind the corners of the mouth
    if dense:                                               # single lashes; they move with the lids
        rng = np.random.default_rng(look["seed"] + 5); Xl, Fl, Wl = [], [], []; o = 0; tr = cKDTree(s.x)
        for P, _ in lash_hairs(s, rng)[::2]:
            P = P[rng.permutation(len(P))[:58 if p.sex == "f" else 34]]; a0, a1, a2 = P[:, 0], P[:, 3], P[:, -1]; sd = n_rows(np.cross(a2 - a0, V(0, -1, .2))) * .00016; v = np.stack([a0 - sd, a0 + sd, a1 - sd * .7, a1 + sd * .7, a2], 1); n = len(P); i = np.arange(n)[:, None, None] * 5; Fl.append((np.array([(0, 1, 3), (0, 3, 2), (2, 3, 4)])[None] + i).reshape(-1, 3) + o); o += 5 * n; Xl.append(v.reshape(-1, 3)); j = tr.query(a0)[1]; side = "eyelid_L" if a0[:, 0].mean() > s.E[0] else "eyelid_R"; q = np.zeros((n, nb)); q[:, ix["head"]] = 1
            if side in ix: q[:, ix["head"]] = 0; q[:, ix[side]] = 1
            Wl.append(np.repeat(q, 5, 0))
        X_ = go(np.concatenate(Xl)); f = np.concatenate(Fl); out.append(Part("SKIN", X_, f, np.zeros((len(f), 3, 2)) + V(1.5 * e_, 1 - .5 * e_), np.concatenate(Wl), np.tile(V(0, -1, .5) @ R.T, (len(X_), 1)), np.tile(V(.12, .22, .22), (len(X_), 1))))
    return out + web_hair(w, s, look, dense, far)


def far_skin(s, x, W, N):
    """Head for a distance: a coarse net laid over the outermost skin exactly along the picture's own directions, so that brows and mouth stay where they are painted."""
    from people_web import Part
    P = s.mm(s.x); ok = np.where(~s.nostril() & ~np.isin(np.arange(len(P)), s.Q[s.inside]))[0]; th = np.arctan2(P[ok, 0], -(P[ok, 1] - s.AXIS)); rad = np.hypot(P[ok, 0], P[ok, 1] - s.AXIS); tip, low = s.at(5054)[2], s.at(747)[2]; a = np.radians([-180, -112, -66, -40, -18, 0, 18, 40, 66, 112, 180]); z = np.array([P[ok][(np.abs(P[ok, 0]) < 25) & (P[ok, 1] < 60), 2].min() + 3, -168, low - 14, low + 9, s.lipline, tip, -9, 24, 72.0]); A, Z = np.meshgrid(a, z); q = np.c_[np.r_[th, th - 2 * np.pi, th + 2 * np.pi] * 80, np.tile(P[ok, 2], 3)]; d, i = cKDTree(q).query(np.c_[A.ravel() * 80, Z.ravel()], 6); i = i % len(ok); j = ok[i[np.arange(len(i)), np.where(d < d[:, :1] + 5, rad[i], 0).argmax(1)]]
    n, m = A.shape; t = np.abs(A.ravel()) / np.pi; uv = np.stack([.5 + .488 * np.sign(A.ravel()) * (1 - (1 - t) ** 2.2), STRIP * np.interp(Z.ravel(), [-262, -128, 72, 116], [.006, .11, .92, .994])], 1); f = np.array([g for y in range(n - 1) for k in range(m - 1) for g in ((y * m + k, y * m + k + 1, (y + 1) * m + k + 1), (y * m + k, (y + 1) * m + k + 1, (y + 1) * m + k))]); n = vnormals(x[j], f); n = n * np.sign((n * N[j]).sum(1).mean()); q = n.reshape(len(z), len(a), 3); q[:, 0] = q[:, -1] = n_rows(q[:, 0] + q[:, -1]); n = q.reshape(-1, 3); return Part("SKIN", x[j], f, uv[f], W[j], n)


def thin(q, n, care):
    """Fewer triangles with the same outline; places with a high `care` keep more of them. Weights and normals come from the full surface."""
    import bpy
    from people_web import Part
    if len(q.T) <= n: return q
    me = bpy.data.meshes.new("t"); me.from_pydata(q.v.tolist(), [], q.T.tolist()); me.uv_layers.new(name="u").data.foreach_set("uv", q.uv.astype("f4").ravel()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); g = o.vertex_groups.new(name="g")
    for l in range(11): i = np.where(np.where(care >= 1, 10, np.minimum(np.round(care * 10), 9)) == l)[0]; g.add(i.tolist(), 1.0 if l == 10 else l / 11.5, "REPLACE") if len(i) else None
    md = o.modifiers.new("d", "DECIMATE"); md.vertex_group = "g"; md.invert_vertex_group = True; md.use_collapse_triangulate = True; md.vertex_group_factor = 2.5; lo, hi = 0.0, 1.0; best = None
    for _ in range(9):
        md.ratio = (lo + hi) / 2; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); k = sum(len(f.vertices) - 2 for f in e.data.polygons)
        if k <= n: lo = md.ratio
        else: hi = md.ratio
    md.ratio = max(lo, .001); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", v); v = v.reshape(-1, 3); t = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get("vertices", t); l = np.empty(len(t), int); e.loop_triangles.foreach_get("loops", l); u = np.empty(len(e.loops) * 2); e.uv_layers[0].data.foreach_get("uv", u); bpy.data.objects.remove(o)
    k, b = nearest_on(v, q.v, q.T, .03); k = np.maximum(k, 0); mix = lambda a: (a[q.T[k]] * b[:, :, None]).sum(1); return Part(q.mat, v, t.reshape(-1, 3), u.reshape(-1, 2)[l].reshape(-1, 3, 2), mix(q.w), n_rows(mix(q.n)), mix(q.col))


def web_hair(w, s, look, dense, far):
    """A closed cap that follows the height of the strands, locks cut along single strands, and behind hanging hair a sheet that nobody can see through."""
    from people_web import Part
    D, p, m = w.D, w.p, w.m; sc = D.scalp; F = p.sex == "f"; st = STYLES[look["hair"]] if F else CUTS[look["hair"]]; tie = F and st.get("tie") is not None; nb = len(w.bones); hd = p.rig.ix["head"]; R, t0 = m.G[0][hd], m.G[1][hd]; a = p.rig.bn["head"][0]; go = lambda X: (X - a) @ R.T + t0; back = lambda X: (X - t0) @ R + a; rng = np.random.default_rng(look["seed"] + 21); out = []
    mel = look.get("melanin", .9); g = look.get("grey", 0); col = (V(.62, .42, .30) * math.exp(-3.55 * mel) * V(1, .84, .72) * 1.5) * (1 - g) + V(.17, .165, .16) * g; col = col * .72; sets, hangs = hair_strands(D, m, dict(look, fly=0.0), .30 if dense else .22); solid = "TRIM" if far else "HAIR"
    wh = lambda X: hair_weights(w, X) if hangs else np.eye(nb)[np.full(len(X), w.ix["head"])]
    # cap
    f = ((sc.inside(sc.V) > -.0035) & (F or shade_m(sc, look["hair"], sc.V) > .50))[sc.T].all(1); us, inv = np.unique(sc.T[f], return_inverse=True); tri = inv.reshape(-1, 3); Vs, Ns = sc.V[us], sc.N[us]; ins = sc.inside(Vs) if F else np.minimum(sc.inside(Vs), (shade_m(sc, look["hair"], Vs) - .55) * .07); top = np.zeros(len(us)); A = np.concatenate([back(q)[:, 1:].reshape(-1, 3) for q in (sets[:1] if not tie else sets[1:2] if hangs else sets[:1])]); d, i = cKDTree(Vs).query(A); h = ((A - Vs[i]) * Ns[i]).sum(1); ok = (d < .045) & (h > 0); o = np.lexsort((h[ok], i[ok])); ii, hh = i[ok][o], h[ok][o]; c = np.bincount(ii, minlength=len(us)); e = np.cumsum(c); top[c > 0] = hh[(e - 1 - (c * (.35 if hangs and not tie else .22)).astype(int))[c > 0]]
    e = np.r_[tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; M = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(us),) * 2); M.data[:] = 1; M = sp.diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M
    for _ in range(6): top = .5 * top + .5 * (M @ top)
    top = np.clip(top, .0035, .013 if F and not tie else .035) * ss(-.0035, .010, ins) + .0006; X = Vs + Ns * top[:, None]; th = np.arctan2(Vs[:, 0] - s.E[0], -(Vs[:, 1] - s.E[1] - sc.ear[1])); q = th[tri]; q = np.where((np.ptp(q, axis=1) > np.pi)[:, None] & (q < 0), q + 2 * np.pi, q); lane = 3.94 * np.abs(th)[tri] / np.pi; v_ = np.interp(ins, [-.0035, .004, .03, .12], [.04, .24, .55, .97]); free = F and not tie
    if free: y = Vs[:, 1] - s.E[1]; lane = 3.94 * np.clip((y + .11) / .31, 0, 1)[tri]; v_ = np.clip(.97 - np.abs(Vs[:, 0] - s.E[0] - part_line(st, y)) / .30, .3, .97)          # away from the parting
    X = go(X); n = vnormals(X, tri); mu = noise(Vs * 1000, 14, 5, 2); shade = (.80 + .20 * mu) * np.interp(ins, [0, .02], [.75, 1]); uv = np.stack([lane / 8 * .99 + .003, v_[tri]], 2); W = wh(X) * 0 + np.eye(nb)[w.ix["head"]]
    out.append(thin(Part(solid, X, tri, uv, W, n, col * shade[:, None]), 128 if far else 2200 if dense else 520, np.clip(ss(.014, .0, ins) * .94, 0, 1)))
    if hangs or st.get("bun"): out.append(curtain(w, s, look, sets, back, go, col, solid, far, dense, tie, wh))
    if far: return out
    # locks: strands spread evenly over the head, cut into flat cards
    near = cKDTree(Vs); budget = (4200 if dense else 780); short = not F or tie; seg = 3 if short else 6; loose = sets[0]
    def cards(A, count, seg, width, lanes, up):
        k = np.linspace(0, A.shape[1] - 1, seg + 1).round().astype(int); f = np.c_[A[:, 0], A[:, A.shape[1] // 2], A[:, -1]] ; count = min(count, len(A)); pick = [int(rng.integers(len(A)))]; d = np.full(len(A), 9.)
        for _ in range(count - 1): d = np.minimum(d, ((f - f[pick[-1]]) ** 2).sum(1)); pick.append(int((d * rng.uniform(.15, 1, len(d))).argmax()))
        B = A[pick][:, k]; t = n_rows(np.gradient(B, axis=1)); Z = back(B).reshape(-1, 3); hgt, Nz, dz = sc.height(Z); lim = top[near.query(Z)[1]] + (.004 + .004 * ss(.012, -.004, sc.inside(Z)) if free else .008); Z = Z - Nz * (np.maximum(hgt - lim, 0) * (Z[:, 2] > s.E[2] - .045) * (dz < .09))[:, None]; B = go(Z).reshape(B.shape); t = n_rows(np.gradient(B, axis=1)); N = sc.N[sc.tree.query(Z)[1]] @ R.T; ax = n_rows((B.reshape(-1, 3) - t0) * V(1, 1, 0)); low = ss(-.03, -.10, Z[:, 2] - s.E[2])[:, None]; N = n_rows(N * (1 - low) + ax * low).reshape(B.shape); N = n_rows(N - (N * t).sum(2, keepdims=True) * t); sd = np.cross(t, N); an = rng.normal(0, .30, len(B)); sd = sd * np.cos(an)[:, None, None] + N * np.sin(an)[:, None, None]; j = seg + 1; wd = (width * rng.uniform(.75, 1.25, len(B)))[:, None, None] * np.interp(np.linspace(0, 1, j), [0, .2, .8, 1], [.75, 1, 1, .8])[None, :, None] / 2; v = np.stack([B - sd * wd, B + sd * wd], 2).reshape(-1, 3); i = (np.arange(len(B))[:, None] * j + np.arange(seg)[None]).ravel() * 2; T = np.r_[np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)]; ln = rng.integers(*lanes, len(B)); uv = np.stack([np.repeat((ln[:, None, None] + V(.03, .97)[None, None]) / 8, j, 1), np.broadcast_to((1 - np.linspace(.01, .99, j))[None, :, None], (len(B), j, 2))], 3).reshape(-1, 2); nn = n_rows(np.repeat((N + V(0, 0, up)).reshape(-1, 3), 2, 0)); sh = np.repeat(rng.uniform(.80, 1.18, len(B)), 2 * j) * np.tile(np.repeat(np.interp(np.linspace(0, 1, j), [0, .25], [.55, 1]), 2), len(B)); return Part("HAIR", v, T, uv[T], wh(v), nn, col * sh[:, None])
    if hangs and not tie: q = back(loose.reshape(-1, 3)).reshape(loose.shape)[:, 1:] - s.E; loose = loose[~((np.abs(q[..., 0]) < .060) & (q[..., 1] < .020) & (q[..., 2] < .034) & (q[..., 2] > -.14)).any(1)]          # nothing lies across the face
    out.append(cards(loose, (budget - (120 if F and not dense else 0)) // (2 * seg), seg, (.0125 if dense else .020) * (.85 if short else 1.6), (4, 7), .25 if short else .05))
    if st.get("plait"): out.pop()
    if not F:                                               # short locks all along the edge of the fade
        r0 = back(loose[:, 0]); q = shade_m(sc, look["hair"], r0); A = loose[(q > .40) & (q < .74)][:, :max(4, loose.shape[1] // 2)]; out.append(cards(A + (A[:, :1] - A[:, 2:3]) * .15, 90 if dense else 40, 1, .010 if dense else .015, (4, 7), .15)) if len(A) > 8 else None
    if F or dense:                                          # short locks across the hairline, thin at their roots, so that the cap has no edge
        A = sets[1] if tie and hangs else sets[0]; r0 = back(A[:, 0]); near_ = (sc.inside(r0) < .0055) & (sc.polar(r0)[0] < 105); A = A[near_][:, :max(4, A.shape[1] * 2 // 5)]; out.append(cards(A + (A[:, :1] - A[:, 3:4]) * .22, (170 if F else 110) if dense else 30, 2, (.011 if F else .008) if dense else .017, (4, 7), .15))
    if F and st.get("bangs"): out.append(cards(sets[-1], 60 if dense else 14, 3, .010 if dense else .015, (4, 8), .1))
    return out


def hair_weights(w, X):
    """Share of the head and of the three hanging joints for points of long hair."""
    z = X[:, 2]; top = w.G[1][w.p.rig.ix["head"]][2] + .02; ends = w.m.x[w.D.C.parts["hair"]][:, 2].min(); t = np.clip((top - z) / (top - ends + 1e-6), 0, 1) * 3; W = np.zeros((len(X), len(w.bones)))
    for k, n in enumerate(("head", "hair1", "hair2", "hair3")): W[:, w.ix.get(n, w.ix["head"])] += np.clip(1 - np.abs(t - k), 0, 1)
    return W


def curtain(w, s, look, sets, back, go, col, solid, far, dense, tie, wh):
    """Closed sheet round what hangs: free hair as an open drum behind the face, a tail or plait as a tube, a bun as a ball."""
    from people_web import Part
    st = STYLES[look["hair"]]; a = back(sets[0] if not st.get("bun") else sets[-2]); nb = len(w.bones)
    if st.get("bun"): q = a.reshape(-1, 3); c = q.mean(0); R_ = np.percentile(np.linalg.norm(q - c, axis=1), 82); v, f = ball(c, R_, None, *((5, 7) if far else (9, 14) if dense else (7, 10))); T = np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]]; ln = np.linspace(0, 1, len(v)); uv = np.stack([.02 + .46 * np.abs(((v[:, 0] - c[0]) / R_)), .45 + .5 * (v[:, 2] - c[2] + R_) / (2 * R_)], 1); x = go(v); return Part(solid, x, T, uv[T], np.eye(nb)[np.full(len(x), w.ix["head"])], n_rows(v - c) @ w.m.G[0][w.p.rig.ix["head"]].T, col * .9)
    n = 5 if far else 11 if dense else 7; q = a.reshape(-1, 3); z1 = np.percentile(a[:, -1, 2], 45)
    if tie: z0 = knot(w.D.scalp, st)[2]; m_ = 6 if far else 7 if st.get("plait") else 10; n = 17 if st.get("plait") and not far else n; zs = np.linspace(z0 - .004, z1, n); th = np.arange(m_) * 2 * np.pi / m_; closed = True
    else: z0 = s.E[2] + .034; m_ = 9 if far else 25 if dense else 15; zs = np.linspace(z0, z1, n); closed = False
    rows, last = [], None
    for z in zs:
        k = np.abs(q[:, 2] - z) < max(.008, (z0 - z1) / n * .5); b = q[k][:, :2]
        if len(b) < 20: rows.append(rows[-1] * V(1, 1, 0) + V(0, 0, z) if rows else None); continue
        if closed: c = np.median(b, 0); an = np.arctan2(b[:, 1] - c[1], b[:, 0] - c[0]); r = np.hypot(*(b - c).T); t_ = th
        else: c = np.array([s.E[0], s.E[1] + w.D.scalp.ear[1]]); an = np.arctan2(b[:, 0] - c[0], b[:, 1] - c[1]); r = np.hypot(*(b - c).T); L_, H_ = max(np.percentile(an, 2.5), -2.05), min(np.percentile(an, 97.5), 2.05); t_ = np.linspace(L_, H_, m_)
        rr = np.array([np.percentile(r[np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < .30], 55 if not closed else 72) if (np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < .30).sum() > 4 else np.nan for x in t_]); rr = np.where(np.isnan(rr), np.nanmedian(rr), rr)
        for _ in range(2): rr = (np.roll(rr, 1) + 2 * rr + np.roll(rr, -1)) / 4 if closed else np.r_[rr[0], (rr[:-2] + 2 * rr[1:-1] + rr[2:]) / 4, rr[-1]]
        rows.append(np.stack([c[0] + rr * (np.cos(t_) if closed else np.sin(t_)), c[1] + rr * (np.sin(t_) if closed else np.cos(t_)), np.full(m_, z)], 1))
    if st.get("plait") and not far:                         # the three strands show as a swelling that changes sides
        for i in range(1, n): c = rows[i].mean(0); rows[i] = c + (rows[i] - c) * (V(1.25, 1.2, 1) if i % 2 else V(.80, .85, 1)) + V((.0040 if i % 4 == 1 else -.0040) * (i % 2), 0, 0)
    v = np.concatenate(rows); j = m_ if closed else m_ - 1; f = []
    for i in range(n - 1):
        for k in range(j): b0, b1 = i * m_ + k, i * m_ + (k + 1) % m_; f += [(b0, b0 + m_, b1 + m_), (b0, b1 + m_, b1)]
    f = np.array(f); u = np.linspace(0, 1, m_); uv = np.stack([np.tile(.01 + .48 * (np.abs(2 * u - 1) if closed else u), n), np.repeat(np.linspace(.92, .02, n), m_)], 1); x = go(v); nn = vnormals(x, f); c3 = np.stack([x[i * m_:(i + 1) * m_].mean(0) for i in range(n)]).repeat(m_, 0); flip = ((x - c3) * nn).sum() < 0; f = f[:, ::-1] if flip else f; nn = -nn if flip else nn; return Part(solid, x, f, uv[f], wh(x), nn, col * .72)
