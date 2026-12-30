"""Zombies: jointed bodies that climb out of the ground, shamble, claw and collapse.

Characters face +z, so their right-hand side is -x. Upper-body positions are measured
from the waist, HIP metres above the ground.
"""

import random
from dataclasses import dataclass
from math import cos, exp, pi, sin

from ..config import ENEMIES, RISE_TIME, WINDUP_TIME
from .builder import Builder
from .interop import three

HIP = 0.95
THIGH = 0.43
SHOULDER = 0.455
BONE = "#cbbf9c"
BRASS = "#c9973f"
STEEL = "#6b7076"
WOUND = "#4a0d0a"
DARK = "#120d0b"
EYES = "#ffa62b"
ACID = "#9dff3c"
DETAIL = 0.55


@dataclass(frozen=True)
class Look:
    """One zombie's body and clothes."""
    skin: str
    shirt: str
    trousers: str
    hair: str | None = "#1d1815"
    bulk: float = 1.0
    sleeves: bool = True
    ribs: bool = False
    outfit: str = "ragged"  # A key of OUTFITS
    style: str = "crop"  # A key of HAIR
    legs: str = "torn"  # torn, jeans, shorts or bare
    trim: str = "#e2dcc8"  # Collars, aprons, scarves


GREASER = "#14110f"
DENIM = "#2c4468"
SWIMSUITS = ("#b8432c", "#2b7f86")

# The Saturday night crowd
LOOKS = {
    "walker": [
        Look("#6f8f72", "#8f1a1d", DENIM, GREASER, outfit="jacket", style="pompadour", legs="jeans"),
        Look("#7b9a72", "#d8c48e", "#39455a", GREASER, sleeves=False, outfit="bowling", style="pompadour", legs="jeans", trim="#a3382a"),
        Look("#78a083", "#d9c9a2", "#d9c9a2", "#22333a", bulk=0.92, sleeves=False, outfit="waitress", style="waves", legs="bare", trim="#a81d20"),
        Look("#7f9c78", "#a3201f", "#26303f", "#1b1614", bulk=0.9, sleeves=False, outfit="blouse", style="ponytail", legs="shorts", trim="#e2dcc8"),
        Look("#7f8a6c", "#a39a86", "#39455a", ribs=True),
    ],
    "runner": [
        Look("#8d9a72", "#8d9a72", SWIMSUITS[0], "#3b2a1c", bulk=0.92, sleeves=False, ribs=True, outfit="swimmer", legs="shorts"),
        Look("#7a9078", "#7a9078", SWIMSUITS[1], "#5a4526", bulk=0.9, sleeves=False, outfit="swimmer", legs="shorts"),
    ],
    "spitter": [Look("#7c9a55", "#c9c4b0", "#3a3a30", hair=None, bulk=1.08, sleeves=False, outfit="cook")],
    "brute": [Look("#66806a", "#1b1a1c", "#2b3a55", GREASER, bulk=1.3, sleeves=False, ribs=True, outfit="vest", style="pompadour", legs="jeans")],
    "usher": [Look("#8d8c7c", "#6d1218", "#17161b", hair=None, bulk=0.88)],
    "projectionist": [Look("#8f8b7a", "#4a4038", "#26211e", hair=None, sleeves=False)],
}


# ---- clothes ------------------------------------------------------------

def _collar(b, color):
    for side in (-1, 1):
        b.rounded("cloth", color, (0.085, 0.018, 0.1), (side * 0.07, 0.505, 0.055), (0.5, side * 0.5, -side * 0.45), 0.006)


def _jacket(b, o):
    """An open jacket with its collar up, over a white T-shirt."""
    b.ball("cloth", "#cfc9b8", (0.085, 0.2, 0.04), (0, 0.3, 0.095))
    b.ball("matte", WOUND, (0.045, 0.06, 0.02), (0.01, 0.27, 0.125))
    for side in (-1, 1):
        b.rounded("cloth", o.shirt, (0.075, 0.34, 0.035), (side * 0.105, 0.29, 0.105), (0, side * 0.45, side * 0.1), 0.014)
        b.rounded("cloth", o.shirt, (0.085, 0.15, 0.022), (side * 0.088, 0.4, 0.13), (0.1, side * 0.35, side * 0.4), 0.008)
        b.rounded("cloth", o.shirt, (0.025, 0.11, 0.13), (side * 0.085, 0.545, -0.005), (0, 0, -side * 0.25), 0.01)
    b.rounded("cloth", o.shirt, (0.16, 0.11, 0.025), (0, 0.55, -0.07), (-0.2, 0, 0), 0.01)
    b.limb("cloth", "#5c1013", (-0.13, 0.075, 0), (0.13, 0.075, 0), 0.115, 0.115)


def _bowling(b, o):
    """A two-tone bowling shirt that has seen better nights."""
    for side in (-1, 1):
        b.rounded("cloth", o.trim, (0.06, 0.36, 0.03), (side * 0.1, 0.27, 0.108), (0, side * 0.4, 0), 0.012)
        b.rounded("cloth", o.trim, (0.06, 0.36, 0.03), (side * 0.1, 0.27, -0.12), (0, -side * 0.4, 0), 0.012)
    for i in range(5):
        b.ball("matte", o.trim, (0.009, 0.009, 0.006), (0, 0.13 + i * 0.075, 0.118 + 0.004 * i), detail=7)
    b.ball("matte", WOUND, (0.055, 0.045, 0.02), (0.03, 0.2, 0.105))
    _collar(b, o.trim)


def _figure(b, o):
    """A narrower waist and fuller chest than the men have."""
    b.ball("cloth", o.shirt, (0.13, 0.09, 0.075), (0, 0.375, 0.075))
    b.ball("cloth", o.shirt, (0.155, 0.1, 0.12), (0, 0.02, 0))


def _waitress(b, o):
    """A carhop in her uniform, still taking orders."""
    _figure(b, o)
    b.limb("cloth", o.shirt, (0, -0.44, 0.015), (0, 0.06, 0), 0.31, 0.135, 20, joints=False)
    b.limb("cloth", o.trim, (0, -0.445, 0.015), (0, -0.41, 0.015), 0.315, 0.302, 20, joints=False)
    b.rounded("cloth", o.trim, (0.19, 0.34, 0.02), (0, -0.16, 0.236), (-0.34, 0, 0), 0.008)  # Apron
    b.rounded("cloth", "#7d1416", (0.1, 0.08, 0.02), (0.02, -0.12, 0.232), (-0.34, 0, 0), 0.006)
    b.limb("cloth", o.trim, (-0.075, 0.07, 0), (0.075, 0.07, 0), 0.07, 0.07)
    b.ball("cloth", o.trim, (0.14, 0.04, 0.125), (0, 0.065, 0))
    for side in (-1, 1):  # Bow at the back
        b.ball("cloth", o.trim, (0.07, 0.035, 0.02), (side * 0.07, 0.07, -0.135), (0, 0, side * 0.4))
    b.rounded("matte", "#efe7d0", (0.06, 0.025, 0.008), (-0.075, 0.4, 0.143), (0, -0.3, 0), 0.003)  # Name badge
    b.ball("matte", WOUND, (0.05, 0.06, 0.02), (0.07, 0.27, 0.1))
    _collar(b, o.trim)
    # Cap
    b.rounded("cloth", o.trim, (0.14, 0.055, 0.06), (0, 0.8, 0.045), (-0.25, 0, 0), 0.015)
    b.rounded("cloth", "#efe7d0", (0.145, 0.018, 0.064), (0, 0.775, 0.053), (-0.25, 0, 0), 0.006)


def _blouse(b, o):
    """A spotted blouse, knotted at the front."""
    _figure(b, o)
    for i in range(13):  # Spots
        a, y = i * 2.4, 0.12 + (i * 0.618 % 1) * 0.33
        r = 0.152 if y < 0.3 else 0.178
        b.ball("matte", o.trim, (0.013, 0.013, 0.006), (sin(a) * r, y, cos(a) * r * (0.72 if cos(a) < 0 else 0.76)), (0, a, 0), detail=6)
    for side in (-1, 1):
        b.ball("cloth", o.shirt, (0.05, 0.022, 0.018), (side * 0.045, 0.085, 0.125), (0, 0, side * 0.5))
    b.ball("matte", WOUND, (0.04, 0.05, 0.02), (-0.06, 0.2, 0.1))
    _collar(b, o.shirt)


def _swimmer(b, o):
    """Straight from the lake: bare, grey and torn open."""
    b.ball("cloth", "#e2dcc8", (0.157, 0.022, 0.118), (0, 0.06, 0))
    for side in (-1, 1):
        b.ball("matte", o.skin, (0.075, 0.05, 0.03), (side * 0.07, 0.385, 0.092))
        for i in range(3):
            b.ball("matte", o.skin, (0.034, 0.024, 0.016), (side * 0.036, 0.16 + i * 0.05, 0.098), detail=8)
    for i in range(3):  # Claw marks
        b.limb("matte", WOUND, (-0.13 + i * 0.03, 0.42, 0.11), (-0.09 + i * 0.03, 0.27, 0.118), 0.008, 0.004, 5)


def _cook(b, o):
    """The diner's cook. Do not ask what is in the burgers."""
    b.rounded("cloth", "#d6d0bd", (0.26, 0.42, 0.02), (0, -0.15, 0.15), (-0.12, 0, 0), 0.008)
    for i, (x, y) in enumerate(((-0.06, -0.08), (0.07, -0.2), (0.0, -0.28), (-0.09, -0.25))):
        b.ball("matte", WOUND, (0.03 + i * 0.006, 0.035, 0.006), (x, y, 0.164 - y * 0.12 - 0.02), detail=8)
    for side in (-1, 1):
        b.limb("cloth", "#d6d0bd", (side * 0.07, 0.5, 0.05), (side * 0.13, 0.33, 0.13), 0.014, 0.014, 6)
    b.rounded("cloth", "#e8e2cf", (0.1, 0.085, 0.2), (0, 0.8, 0.03), (-0.12, 0, 0.12), 0.02)  # Paper hat
    b.box("matte", "#a81d20", (0.104, 0.02, 0.204), (0, 0.785, 0.03), (-0.12, 0, 0.12))


def _vest(b, o):
    """A leather waistcoat and a chain on a very large biker."""
    for side in (-1, 1):
        b.rounded("matte", o.shirt, (0.09, 0.36, 0.035), (side * 0.12, 0.28, 0.1), (0, side * 0.5, 0), 0.014)
        b.ball("hard", STEEL, (0.012, 0.012, 0.008), (side * 0.1, 0.4, 0.137), detail=7)
        b.ball("hard", STEEL, (0.012, 0.012, 0.008), (side * 0.12, 0.2, 0.132), detail=7)
    for i in range(7):
        b.ball("hard", "#a9afb5", (0.017, 0.011, 0.011), (0.06 + i * 0.018, 0.02 - 0.05 * sin(i * pi / 6), 0.125 - i * 0.012), detail=7)


OUTFITS = {"jacket": _jacket, "bowling": _bowling, "waitress": _waitress, "blouse": _blouse,
           "swimmer": _swimmer, "cook": _cook, "vest": _vest}


# ---- hair ---------------------------------------------------------------

def _cap(b, o, y, z, cover=0.45):
    b.ball("matte", o.hair, (0.09, 0.093, 0.103), (0, y + 0.034, z - 0.022), (-0.3, 0, 0), cover=pi * cover)


def _crop(b, o, y, z):
    _cap(b, o, y, z)
    for i in range(6):
        x = -0.06 + i * 0.024
        b.limb("matte", o.hair, (x, y + 0.07, z + 0.04), (x * 1.25, y + 0.045 - 0.012 * (i % 3), z + 0.086), 0.011, 0.004, 5)


def _pompadour(b, o, y, z):
    _cap(b, o, y, z, 0.5)
    b.ball("matte", o.hair, (0.075, 0.05, 0.07), (0, y + 0.115, z + 0.045), (-0.35, 0, 0))
    b.ball("matte", o.hair, (0.06, 0.036, 0.04), (0.008, y + 0.13, z + 0.09), (-0.6, 0, 0.1))
    b.limb("matte", o.hair, (0.03, y + 0.12, z + 0.12), (0.012, y + 0.06, z + 0.108), 0.012, 0.004, 6)  # A loose curl
    for side in (-1, 1):
        b.limb("matte", o.hair, (side * 0.082, y + 0.05, z + 0.02), (side * 0.05, y - 0.01, z - 0.1), 0.024, 0.02, 7)
        b.rounded("matte", o.hair, (0.012, 0.06, 0.024), (side * 0.083, y - 0.005, z + 0.025), bevel=0.004)


def _waves(b, o, y, z):
    _cap(b, o, y, z, 0.55)
    for side in (-1, 1):
        for i in range(5):  # Rolling down to the shoulders
            b.ball("matte", o.hair, (0.036, 0.036, 0.045), (side * (0.078 + 0.012 * sin(i * 1.9)), y + 0.05 - i * 0.043, z - 0.035 - 0.004 * i), detail=10)
        b.limb("matte", o.hair, (side * 0.02, y + 0.105, z + 0.062), (side * 0.078, y + 0.055, z + 0.05), 0.027, 0.023, 8)
    b.ball("matte", o.hair, (0.085, 0.115, 0.045), (0, y - 0.045, z - 0.085))


def _ponytail(b, o, y, z):
    _cap(b, o, y, z, 0.52)
    b.ball("matte", o.hair, (0.05, 0.034, 0.036), (0, y + 0.118, z + 0.058))  # Rolled fringe
    b.limb("cloth", "#b3201c", (-0.084, y + 0.045, z + 0.01), (0, y + 0.118, z + 0.015), 0.017, 0.02, 7)
    b.limb("cloth", "#b3201c", (0.084, y + 0.045, z + 0.01), (0, y + 0.118, z + 0.015), 0.017, 0.02, 7)
    for side in (-1, 1):
        b.ball("cloth", "#b3201c", (0.032, 0.015, 0.018), (side * 0.028, y + 0.142, z + 0.02), (0, 0, side * 0.6), detail=8)
    last = (0, y + 0.06, z - 0.115)
    for i in range(1, 5):
        spot = (0.012 * sin(i * 2), y + 0.06 - i * 0.052, z - 0.115 - 0.035 * sin(i * 0.9))
        b.limb("matte", o.hair, last, spot, 0.034 - i * 0.003, 0.031 - i * 0.004, 8)
        last = spot


HAIR = {"crop": _crop, "pompadour": _pompadour, "waves": _waves, "ponytail": _ponytail}


def _torso(b, kind, o):
    top = "matte" if o.outfit == "swimmer" else "cloth"
    b.ball("cloth", o.trousers, (0.16, 0.12, 0.12), (0, 0, 0))
    b.ball(top, o.shirt, (0.118 if o.outfit in ("waitress", "blouse") else 0.145, 0.19, 0.105), (0, 0.17, 0))
    b.ball(top, o.shirt, (0.185, 0.18, 0.125), (0, 0.36, -0.015))
    b.limb(top, o.shirt, (-0.16, 0.45, -0.025), (0.16, 0.45, -0.025), 0.068, 0.068)
    b.ball(top, o.shirt, (0.15, 0.1, 0.09), (0, 0.44, -0.075))  # Hunched back
    if o.outfit not in ("swimmer", "waitress", "jacket"):
        b.rounded("matte", DARK, (0.285, 0.032, 0.2), (0, 0.062, 0), bevel=0.015)
    for i in range(7 if o.outfit in ("ragged", "bowling", "cook") else 0):  # Ragged hem
        x = -0.13 + i * 0.043
        z = 0.105 - abs(x) * 0.35
        for side in (-1, 1):
            b.box("cloth", o.shirt, (0.036, 0.05 + 0.035 * ((i * 5) % 3), 0.008),
                  (x, 0.035, side * z), (side * 0.1, 0, 0.12 * (i % 3 - 1)))
    # Throat and torn collar
    b.ball("matte", o.skin, (0.085, 0.03, 0.06), (0, 0.497, 0.03))
    if o.ribs:
        b.ball("matte", WOUND, (0.075, 0.1, 0.05), (0.065, 0.3, 0.085))
        for i in range(4):
            y = 0.235 + i * 0.037
            b.limb("matte", BONE, (0.005, y + 0.006, 0.131), (0.07, y, 0.136), 0.0085, 0.0085, 6)
            b.limb("matte", BONE, (0.07, y, 0.136), (0.128, y + 0.014, 0.095), 0.0085, 0.006, 6)
    elif o.outfit == "ragged":
        b.ball("matte", WOUND, (0.05, 0.035, 0.02), (-0.06, 0.24, 0.1))
        b.ball("matte", WOUND, (0.03, 0.06, 0.02), (0.08, 0.36, 0.108), (0, 0, 0.5))
    if kind == "spitter":  # Swollen belly, with acid glowing through
        b.ball("matte", o.skin, (0.2, 0.2, 0.19), (0, 0.17, 0.075), detail=18)
        for x, y, r in ((-0.07, 0.24, 0.035), (0.08, 0.17, 0.045), (-0.02, 0.09, 0.03), (0.02, 0.29, 0.024)):
            b.ball("glow", ACID, (r, r, r * 0.5), (x, y, 0.245 - (x * x + (y - 0.17) ** 2) * 2.4))
    if kind == "brute":
        b.ball("matte", o.skin, (0.2, 0.15, 0.12), (0, 0.45, -0.07))
        for side in (-1, 1):
            b.ball("matte", o.skin, (0.105, 0.1, 0.1), (side * 0.19, 0.47, -0.01))
        for i in range(4):  # Spine
            b.ball("matte", BONE, (0.018, 0.02, 0.03), (0, 0.32 + i * 0.065, -0.155 - 0.02 * (i > 1)))


def _head(b, kind, o):
    b.limb("matte", o.skin, (0, 0.46, 0), (0, 0.6, 0.035), 0.055, 0.047)
    y, z = 0.675, 0.045
    b.ball("matte", o.skin, (0.083, 0.098, 0.1), (0, y + 0.015, z - 0.005), detail=18)
    b.ball("matte", o.skin, (0.062, 0.05, 0.055), (0, y - 0.045, z + 0.04))  # Cheeks
    for side in (-1, 1):
        b.ball("matte", DARK, (0.024, 0.021, 0.016), (side * 0.033, y + 0.012, z + 0.081), detail=10)
        b.ball("glow", EYES, (0.0105, 0.0095, 0.008), (side * 0.033, y + 0.01, z + 0.094), detail=10)
        b.limb("matte", o.skin, (side * 0.058, y + 0.04, z + 0.078), (side * 0.012, y + 0.03, z + 0.095), 0.011, 0.01, 7)
        b.ball("matte", o.skin, (0.012, 0.026, 0.018), (side * 0.085, y - 0.002, z - 0.01), detail=8)
    b.ball("matte", DARK, (0.013, 0.015, 0.008), (0, y - 0.02, z + 0.094), detail=8)  # Rotted nose
    # Gaping mouth and hanging jaw
    b.ball("matte", ACID if kind == "spitter" else "#1a0504", (0.037, 0.036, 0.02), (0, y - 0.072, z + 0.074))
    b.ball("matte", o.skin, (0.05, 0.022, 0.05), (0.004, y - 0.112, z + 0.035), (0.15, 0, 0.06))
    for i in range(5):
        x = -0.024 + i * 0.012
        b.box("matte", BONE, (0.009, 0.015, 0.007), (x, y - 0.049, z + 0.091 - abs(x) * 0.3))
        if i != 1:
            b.box("matte", BONE, (0.009, 0.013, 0.007), (x + 0.003, y - 0.096, z + 0.083 - abs(x) * 0.3))
    b.ball("matte", WOUND, (0.03, 0.036, 0.022), (0.052, y - 0.04, z + 0.06), (0, 0.5, 0))
    if o.hair:
        HAIR[o.style](b, o, y, z)
    else:
        b.ball("matte", WOUND, (0.036, 0.02, 0.04), (-0.035, y + 0.095, z - 0.005), (0, 0, 0.4))
        b.ball("matte", BONE, (0.022, 0.014, 0.026), (-0.035, y + 0.102, z - 0.005), (0, 0, 0.4))


def _arm(detail, o, side, kind):
    """One reaching arm, measured from its shoulder."""
    b = Builder(detail)
    thick = {"brute": 1.45, "projectionist": 1.2}.get(kind, 1)
    elbow = (side * 0.085, -0.13 if side < 0 else -0.2, 0.23)
    hand = (side * 0.01, -0.06 if side < 0 else -0.17, 0.5)
    middle = tuple(e * 0.62 for e in elbow)
    bare = o.outfit in ("swimmer", "vest")
    b.limb("matte" if bare else "cloth", o.skin if bare else o.shirt, (0, 0, 0), elbow if o.sleeves else middle, 0.066 * thick, 0.055 * thick)
    if o.sleeves:
        cuff = tuple(e + (h - e) * 0.45 for e, h in zip(elbow, hand))
        b.limb("cloth", o.shirt, elbow, cuff, 0.054, 0.05)
    b.limb("matte", o.skin, middle, elbow, 0.046 * thick, 0.041 * thick)
    b.limb("matte", o.skin, elbow, hand, 0.042 * thick, 0.026 * thick)
    b.ball("matte", WOUND, (0.02 * thick, 0.026 * thick, 0.05),
           tuple((e + h) / 2 + d for e, h, d in zip(elbow, hand, (side * 0.02 * thick, 0.012, 0))))
    hx, hy, hz = hand
    b.ball("matte", o.skin, (0.036 * thick, 0.018 * thick, 0.044 * thick), (hx, hy, hz + 0.02))
    for i in range(4):  # Clawed fingers
        x = (i - 1.5) * 0.02 * thick
        knuckle = (hx + x * 1.35, hy + 0.012, hz + (0.09 - abs(i - 1.5) * 0.008) * thick)
        tip = (hx + x * 1.6, hy - 0.035 * thick, knuckle[2] + 0.035 * thick)
        b.limb("matte", o.skin, (hx + x, hy, hz + 0.045), knuckle, 0.0105 * thick, 0.009 * thick, 7)
        b.limb("matte", DARK if i % 2 else o.skin, knuckle, tip, 0.0088 * thick, 0.0045 * thick, 7)
    b.limb("matte", o.skin, (hx - side * 0.025 * thick, hy, hz + 0.01),
           (hx - side * 0.06 * thick, hy - 0.02, hz + 0.06 * thick), 0.0115 * thick, 0.006 * thick, 7)
    return b


def _uniform(b):
    """What is left of the Usher's jacket, and what was done to him."""
    for side in (-1, 1):
        for i in range(4):  # Two rows of brass buttons
            b.ball("hard", BRASS, (0.014, 0.014, 0.009), (side * (0.05 + i * 0.007), 0.13 + i * 0.075, 0.108 + i * 0.004), detail=9)
        b.rounded("cloth", "#8a1a20", (0.15, 0.03, 0.15), (side * 0.19, 0.525, -0.02), (0, 0, -side * 0.25), 0.012)
        for i in range(6):  # Gold fringe on the shoulders
            z = -0.085 + i * 0.026
            b.limb("hard", BRASS, (side * 0.262, 0.505, z), (side * 0.272, 0.455, z), 0.007, 0.005, 5)
        b.limb("hard", STEEL, (side * 0.13, 0.5, -0.05), (side * 0.2, 0.66, -0.14), 0.015, 0.015, 8)  # Bolts
        b.limb("hard", "#3f4348", (side * 0.2, 0.66, -0.14), (side * 0.212, 0.69, -0.155), 0.03, 0.03, 6)
    b.ball("matte", WOUND, (0.05, 0.1, 0.03), (0, 0.26, 0.098))
    b.limb("glow", "#b9a4ff", (0, 0.2, 0.13), (0, 0.32, 0.135), 0.017, 0.017, 9)  # The tube that keeps him going
    for y in (0.185, 0.335):
        b.limb("hard", STEEL, (-0.1, y, 0.105), (0.1, y, 0.105), 0.012, 0.012, 7)
    # Pillbox hat with a strap, and a clamp holding the jaw on
    b.limb("cloth", "#6d1218", (0.01, 0.745, 0.03), (0.02, 0.825, 0.02), 0.086, 0.08, 18, joints=False)
    b.ball("cloth", "#6d1218", (0.08, 0.012, 0.08), (0.02, 0.825, 0.02), (-0.12, 0, -0.12))
    b.limb("hard", BRASS, (0.01, 0.76, 0.03), (0.012, 0.775, 0.029), 0.0865, 0.0865, 18, joints=False)
    b.ball("hard", BRASS, (0.012, 0.012, 0.012), (0.021, 0.842, 0.02), detail=8)
    for side in (-1, 1):
        b.limb("matte", DARK, (side * 0.085, 0.75, 0.04), (side * 0.052, 0.565, 0.085), 0.006, 0.006, 6)
        b.limb("hard", STEEL, (side * 0.092, 0.64, 0.05), (side * 0.045, 0.595, 0.13), 0.009, 0.009, 6)
        b.limb("hard", STEEL, (side * 0.085, 0.645, 0.05), (side * 0.13, 0.65, 0.05), 0.012, 0.012, 6)


def _hook_arm(detail, o, side):
    """An arm with one joint too many, ending in a hook."""
    b = Builder(detail)
    elbow, wrist = (side * 0.17, -0.3, 0.12), (side * 0.12, -0.24, 0.56)
    hand = (side * 0.03, -0.42, 0.88)
    b.limb("cloth", o.shirt, (0, 0, 0), elbow, 0.06, 0.046)
    cuff = tuple(e + (w - e) * 0.3 for e, w in zip(elbow, wrist))
    b.limb("cloth", o.shirt, elbow, cuff, 0.047, 0.052)
    b.limb("matte", o.skin, elbow, wrist, 0.036, 0.031)
    b.limb("matte", o.skin, wrist, hand, 0.031, 0.024)
    b.limb("matte", BONE, wrist, (wrist[0] + side * 0.03, wrist[1] + 0.1, wrist[2] - 0.03), 0.016, 0.006, 6)
    for joint, r in ((cuff, 0.054), (wrist, 0.041)):  # Straps, bolted through
        b.ball("hard", STEEL, (r, r * 0.7, r), joint, detail=10)
        b.limb("hard", "#3f4348", (joint[0] - 0.07, joint[1], joint[2]), (joint[0] + 0.07, joint[1], joint[2]), 0.01, 0.01, 6)
    for i in range(6):  # Stitches
        t = 0.45 + i * 0.09
        x, y, z = (e + (w - e) * t for e, w in zip(elbow, wrist))
        b.limb("matte", DARK, (x - 0.018, y + 0.034, z), (x + 0.018, y + 0.034, z + 0.008), 0.004, 0.004, 5)
    hx, hy, hz = hand
    b.ball("matte", WOUND, (0.034, 0.034, 0.045), hand, detail=10)
    points = [(hx, hy, hz)]
    for i in range(9):  # The hook curls down and back
        a = -0.5 + i * 0.42
        points.append((hx, hy - 0.12 + cos(a) * 0.12, hz + 0.12 + sin(a) * 0.12))
    for i, (p, q) in enumerate(zip(points, points[1:])):
        b.limb("hard", "#9aa0a6", p, q, 0.018 - i * 0.0016, 0.0165 - i * 0.0016, 7)
    return b


def _leg(detail, o, side):
    thigh, shin = Builder(detail), Builder(detail)
    if o.legs in ("shorts", "bare"):
        slim = 0.9 if o.outfit in ("waitress", "blouse") else 1
        thigh.limb("matte", o.skin, (0, 0.02, 0), (0, -THIGH, 0), 0.082 * slim, 0.054 * slim)
        if o.legs == "shorts":
            thigh.limb("cloth", o.trousers, (0, 0.02, 0), (0, -0.2, 0), 0.098, 0.1, joints=False)
            thigh.ball("cloth", o.trousers, (0.098, 0.07, 0.098), (0, 0.02, 0))
        shin.limb("matte", o.skin, (0, 0, 0), (0, -0.44, -0.012), 0.052 * slim, 0.033 * slim)
        if side > 0:
            shin.ball("matte", WOUND, (0.026, 0.08, 0.018), (0.012, -0.2, 0.034))
            shin.limb("matte", BONE, (0.012, -0.15, 0.046), (0.01, -0.25, 0.04), 0.009, 0.008, 6)
        if o.outfit == "swimmer":
            shin.rounded("matte", o.skin, (0.08, 0.055, 0.22), (0, -0.487, 0.045), bevel=0.022)
        else:  # Ankle socks and saddle shoes
            shin.limb("cloth", "#d9d2bf", (0, -0.4, -0.012), (0, -0.46, -0.005), 0.044, 0.042, joints=False)
            shin.rounded("matte", "#d9d2bf", (0.08, 0.07, 0.21), (0, -0.472, 0.04), bevel=0.025)
            shin.rounded("matte", o.trim if o.outfit == "waitress" else GREASER, (0.084, 0.06, 0.07), (0, -0.465, 0.035), bevel=0.015)
        return thigh, shin
    thigh.limb("cloth", o.trousers, (0, 0.02, 0), (0, -THIGH, 0), 0.09, 0.06)
    if o.legs == "jeans":  # Turned up over heavy boots
        shin.limb("cloth", o.trousers, (0, 0, 0), (0, -0.36, -0.01), 0.062, 0.062)
        shin.limb("cloth", "#8fa3bd", (0, -0.33, -0.01), (0, -0.39, -0.01), 0.072, 0.072, joints=False)
        shin.rounded("matte", "#161311", (0.096, 0.09, 0.25), (0, -0.465, 0.045), bevel=0.03)
        shin.rounded("matte", "#0a0909", (0.102, 0.026, 0.262), (0, -0.503, 0.045), bevel=0.008)
    elif side > 0:  # Torn off at the knee, with a bare shin and a missing shoe
        shin.limb("cloth", o.trousers, (0, 0, 0), (0, -0.12, 0), 0.06, 0.064)
        shin.limb("matte", o.skin, (0, -0.08, 0), (0, -0.44, -0.012), 0.046, 0.034)
        shin.limb("matte", BONE, (0.012, -0.2, 0.032), (0.008, -0.31, 0.026), 0.012, 0.01, 7)
        shin.ball("matte", WOUND, (0.03, 0.08, 0.02), (0.01, -0.25, 0.024))
        shin.rounded("matte", o.skin, (0.08, 0.055, 0.22), (0, -0.487, 0.045), bevel=0.022)
        for i in range(4):
            shin.ball("matte", o.skin, (0.011, 0.011, 0.02), (-0.028 + i * 0.019, -0.497, 0.155), detail=7)
    else:
        shin.limb("cloth", o.trousers, (0, 0, 0), (0, -0.4, -0.012), 0.06, 0.056)
        shin.rounded("matte", "#231d18", (0.094, 0.085, 0.25), (0, -0.47, 0.045), bevel=0.03)
        shin.rounded("matte", "#0f0d0c", (0.098, 0.022, 0.262), (0, -0.505, 0.045), bevel=0.008)
    return thigh, shin


def prototype(kind, look, surfaces, detail=DETAIL, dress=None):
    root = three.Group.new()
    body = Builder(detail)
    _torso(body, kind, look)
    _head(body, kind, look)
    if look.outfit in OUTFITS:
        OUTFITS[look.outfit](body, look)
    if kind == "usher":
        _uniform(body)
    if dress:
        dress(body, look)
    upper = body.build(surfaces, shadow=True)
    upper.name = "upper"
    upper.position.y = HIP
    root.add(upper)
    for side, tag in ((-1, "r"), (1, "l")):
        make = _hook_arm(detail, look, side) if kind == "usher" else _arm(detail, look, side, kind)
        arm = make.build(surfaces, shadow=True)
        arm.name = f"arm_{tag}"
        arm.position.set(side * 0.205, SHOULDER, 0)
        upper.add(arm)
        thigh, shin = (part.build(surfaces, shadow=True) for part in _leg(detail, look, side))
        thigh.name, shin.name = f"thigh_{tag}", f"shin_{tag}"
        thigh.position.set(side * 0.095, HIP - 0.005, 0)
        shin.position.y = -THIGH
        thigh.add(shin)
        root.add(thigh)
    scale = ENEMIES[kind].scale
    root.scale.set(scale * look.bulk, scale, scale * look.bulk)
    return root


class ZombieView:
    """The model for one enemy, kept in step with its simulation object."""

    FALL_TIME = 0.7
    REST_TIME = 4.0

    def __init__(self, model):
        self.root = model.clone()
        self.root.rotation.order = "YXZ"
        find = self.root.getObjectByName
        self.upper = find("upper")
        self.arms = (find("arm_r"), find("arm_l"))
        self.thighs = (find("thigh_l"), find("thigh_r"))
        self.shins = (find("shin_l"), find("shin_r"))
        self.time = random.random() * 20
        self.stride = random.random() * 6
        self.limp = random.uniform(0.45, 0.8)  # How well the bad leg works
        self.tilt = random.uniform(-0.12, 0.12)
        self.gait = 0  # 0 standing, 1 in full stride
        self.flinch = 0
        self.swing = 0
        self.shield = 0  # The Usher covers his eyes from the light
        self.fallen = 0
        self.fall_direction = -1

    def hit(self):
        self.flinch = 1

    def attack(self):
        self.swing = 1

    def update(self, enemy, dt):
        speed = enemy.spec.speed
        fast = min(1, speed / 6)
        self.gait += ((1 if enemy.moving else 0) - self.gait) * (1 - exp(-8 * dt))
        self.stride += dt * (2.6 + speed * 1.5) * enemy.pace
        self.flinch *= exp(-9 * dt)
        self.swing = max(0, self.swing - dt / (WINDUP_TIME * 1.8))
        self.shield += (enemy.lit - self.shield) * (1 - exp(-10 * dt))
        self.pose(dt, self.gait * (0.3 + speed * 0.08), fast)
        depth = max(0, enemy.rising) / RISE_TIME
        self.root.position.set(enemy.pos[0], self.root.position.y - 2.1 * depth * enemy.spec.scale, enemy.pos[2])
        self.root.rotation.y = enemy.yaw
        if depth:  # Arms first, clawing at the air
            for i, arm in enumerate(self.arms):
                arm.rotation.x = -1.5 * depth ** 0.5 + sin(self.time * 7 + i * 2) * 0.25 * depth

    def pose(self, dt, reach, fast=0):
        """Legs, arms and upper body for a stride of the given reach."""
        self.time += dt
        for i, phase in enumerate((self.stride, self.stride + pi)):
            step = reach * (1 if i or fast > 0.8 else self.limp)
            stance = (1 - self.gait) * (0.12 if i else -0.2)
            lift = max(0, cos(phase)) * step * 1.4
            self.thighs[i].rotation.x = -sin(phase) * step + stance - lift * 0.35
            self.shins[i].rotation.x = lift + 0.16
        # Raise both arms, then slash down as the blow lands
        s = 1 - self.swing if self.swing else 0
        slash = -sin(min(1, s / 0.45) * pi / 2) * 1.1 if s < 0.5 else -1.1 + (s - 0.5) * 3.4
        slash = slash * min(1, self.swing * 5) if self.swing else 0
        for i, arm in enumerate(self.arms):
            wave = sin(self.time * (2.1 + fast * 5) + i * 2.4)
            cover = self.shield * (0 if self.swing else 1)
            arm.rotation.set(slash + wave * 0.13 - self.flinch * 0.4 - cover * 0.95,
                             wave * 0.07 + cover * (0.35 if i == 0 else -0.35), 0)
        sway = sin(self.stride) * self.gait * (1 - fast * 0.6)
        self.upper.rotation.set(
            0.13 + fast * 0.2 * self.gait - self.flinch * 0.35 + max(0, slash) * 0.3 + sin(self.time * 1.7) * 0.03,
            sway * 0.16, self.tilt + sway * 0.1)
        self.root.position.y = -(1 - cos(reach * 0.8)) * 0.45 * (0.5 + 0.5 * cos(self.stride * 2))

    def die(self):
        self.fall_direction = random.choice((-1, -1, 1))
        self.root.rotation.z = random.uniform(-0.15, 0.15)

    def fall(self, dt):
        """Advance the death animation. Returns False once the body should be removed."""
        self.fallen += dt
        t = min(1, self.fallen / self.FALL_TIME)
        blend = min(1, 8 * dt)
        self.root.rotation.x = self.fall_direction * t * t * (pi / 2)
        sink = max(0, self.fallen - self.REST_TIME) * 0.5
        self.root.position.y = 0.14 * t * t - sink
        for i in (0, 1):
            self.shins[i].rotation.x += ((0.5 if i else 0.15) - self.shins[i].rotation.x) * blend
            self.thighs[i].rotation.x += ((-0.35 if i else 0.05) - self.thighs[i].rotation.x) * blend
            self.arms[i].rotation.x += ((-0.9 if i else 0.5) - self.arms[i].rotation.x) * blend
        self.upper.rotation.x *= 1 - min(1, 5 * dt)
        return sink < 0.5
