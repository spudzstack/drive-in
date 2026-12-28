"""Enemy soldiers: jointed bodies with walking, flinching and falling animations.

Characters face +z, so their right-hand side is -x. Upper-body positions are measured
from the waist, HIP metres above the ground.
"""

import random
from dataclasses import dataclass
from math import cos, exp, pi, sin

from ..config import ENEMIES
from .builder import Builder
from .guns import BLACK, GLOVE, STEEL, VOID, rifle
from .interop import three

HIP = 0.95
THIGH = 0.43
SKIN = "#a8765a"
DETAIL = 0.62


@dataclass(frozen=True)
class Outfit:
    cloth: str
    gear: str
    helmet: str
    lens: str
    bulk: float = 1.0


OUTFITS = {
    "scout": Outfit("#8b8158", "#4d4a35", "#6e6a4a", "#ff7a3c"),
    "runner": Outfit("#5a3a30", "#2c2826", "#8a3b22", "#ffd45a", 0.92),
    "brute": Outfit("#3b3d42", "#1f2124", "#2a2c30", "#ff3b30", 1.22),
}


def _torso(b, kind, o):
    b.ball("soft", o.cloth, (0.165, 0.13, 0.125), (0, 0, 0))
    b.ball("soft", o.cloth, (0.15, 0.19, 0.11), (0, 0.17, 0))
    b.ball("soft", o.cloth, (0.19, 0.18, 0.13), (0, 0.36, -0.005))
    b.limb("soft", o.cloth, (-0.17, 0.455, -0.01), (0.17, 0.455, -0.01), 0.07, 0.07)
    b.rounded("matte", BLACK, (0.32, 0.045, 0.245), (0, 0.055, 0), bevel=0.02)
    b.rounded("hard", STEEL, (0.05, 0.035, 0.012), (0, 0.055, 0.124), bevel=0.004)

    if kind == "runner":  # Light chest rig over a jacket
        for x in (-0.09, 0, 0.09):
            b.rounded("matte", o.gear, (0.075, 0.12, 0.045), (x, 0.24, 0.125), bevel=0.012)
        for x in (-0.1, 0.1):
            b.limb("matte", o.gear, (x, 0.3, 0.12), (x * 0.95, 0.5, 0.04), 0.014, 0.014, 6)
            b.limb("matte", o.gear, (x * 0.95, 0.5, 0.0), (-x * 0.6, 0.22, -0.125), 0.014, 0.014, 6)
        return

    deep = 0.075 if kind == "brute" else 0.055
    b.rounded("matte", o.gear, (0.3, 0.33, deep), (0, 0.32, 0.12), (-0.04, 0, 0), bevel=0.02)
    b.rounded("matte", o.gear, (0.31, 0.36, deep), (0, 0.31, -0.13), bevel=0.02)
    for side in (-1, 1):
        b.rounded("matte", o.gear, (0.055, 0.17, 0.2), (side * 0.165, 0.2, 0), bevel=0.018)
        b.rounded("matte", o.gear, (0.065, 0.03, 0.24), (side * 0.105, 0.505, -0.005), bevel=0.012)
    for i in range(3):  # Magazine pouches
        x = -0.09 + i * 0.09
        b.rounded("matte", o.cloth, (0.078, 0.13, 0.04), (x, 0.215, 0.165), bevel=0.01)
        b.rounded("matte", o.gear, (0.08, 0.04, 0.046), (x, 0.265, 0.166), bevel=0.008)
    for i in range(3):  # Webbing
        b.box("matte", BLACK, (0.26, 0.012, 0.004), (0, 0.34 + i * 0.04, 0.149 + deep * 0.1))
    b.rounded("matte", BLACK, (0.05, 0.11, 0.035), (0.115, 0.4, 0.165), bevel=0.008)
    b.limb("matte", BLACK, (0.13, 0.45, 0.16), (0.15, 0.66, 0.1), 0.004, 0.003, 6)
    b.rounded("matte", o.cloth, (0.25, 0.3, 0.12), (0, 0.33, -0.21), bevel=0.035)
    b.rounded("matte", o.gear, (0.19, 0.13, 0.05), (0, 0.27, -0.28), bevel=0.02)
    if kind == "brute":  # Heavy collar and shoulder plates
        b.rounded("matte", o.gear, (0.3, 0.1, 0.05), (0, 0.55, 0.1), (-0.25, 0, 0), bevel=0.02)
        b.rounded("matte", o.gear, (0.32, 0.12, 0.05), (0, 0.56, -0.12), bevel=0.02)
        for side in (-1, 1):
            b.ball("matte", o.gear, (0.095, 0.085, 0.11), (side * 0.235, 0.465, 0), (0, 0, -side * 0.35))


def _head(b, kind, o):
    b.limb("soft", o.gear, (0, 0.47, -0.01), (0, 0.6, 0.01), 0.062, 0.055)
    y = 0.665
    b.ball("matte", SKIN, (0.076, 0.11, 0.095), (0, y, 0.015))
    b.ball("matte", SKIN, (0.013, 0.02, 0.018), (0, y - 0.01, 0.112), detail=8)
    b.ball("soft", o.gear, (0.081, 0.075, 0.1), (0, y - 0.052, 0.018))  # Face covering
    if kind == "brute":
        b.ball("matte", o.helmet, (0.128, 0.155, 0.148), (0, y + 0.01, 0))
        b.rounded("hard", "#0c0d0f", (0.17, 0.062, 0.05), (0, y + 0.02, 0.128), bevel=0.018)
        b.rounded("glow", o.lens, (0.12, 0.009, 0.006), (0, y + 0.02, 0.154), bevel=0.002)
        b.rounded("matte", o.gear, (0.12, 0.08, 0.06), (0, y - 0.075, 0.115), bevel=0.02)
        for x in (-0.03, 0, 0.03):
            b.box("matte", VOID, (0.012, 0.035, 0.004), (x, y - 0.075, 0.146))
        return
    # Goggles
    b.rounded("matte", BLACK, (0.142, 0.056, 0.05), (0, y + 0.022, 0.085), bevel=0.016)
    b.rounded("hard", o.lens, (0.118, 0.038, 0.012), (0, y + 0.022, 0.109), bevel=0.005)
    if kind == "runner":  # Hood and headscarf
        b.ball("soft", o.cloth, (0.105, 0.135, 0.12), (0, y + 0.02, -0.022))
        b.ball("soft", o.cloth, (0.11, 0.07, 0.1), (0, y - 0.12, -0.05))
        b.rounded("soft", o.helmet, (0.19, 0.036, 0.215), (0, y + 0.062, -0.004), bevel=0.014)
        return
    b.ball("matte", o.helmet, (0.117, 0.125, 0.14), (0, y + 0.03, -0.008), detail=20, cover=pi * 0.56)
    b.rounded("matte", o.helmet, (0.18, 0.016, 0.04), (0, y + 0.056, 0.115), (0.25, 0, 0), bevel=0.006)
    b.rounded("hard", BLACK, (0.035, 0.03, 0.02), (0, y + 0.095, 0.115), (-0.35, 0, 0), bevel=0.004)
    for side in (-1, 1):
        b.rounded("matte", BLACK, (0.028, 0.075, 0.06), (side * 0.102, y - 0.002, -0.005), bevel=0.012)
        b.rounded("matte", BLACK, (0.01, 0.018, 0.09), (side * 0.117, y + 0.055, -0.01), bevel=0.003)
        b.limb("matte", BLACK, (side * 0.09, y - 0.03, 0.02), (0, y - 0.125, 0.06), 0.006, 0.006, 6)


def _arm(b, o, shoulder, elbow, hand):
    b.limb("soft", o.cloth, shoulder, elbow, 0.066, 0.05)
    b.limb("soft", o.cloth, elbow, hand, 0.05, 0.036)
    b.ball("matte", o.gear, (0.056, 0.05, 0.056), elbow)
    b.ball("matte", GLOVE, (0.043, 0.047, 0.05), hand)


def _arms(b, kind, o):
    right, left = (-0.215, 0.455, 0), (0.215, 0.455, 0)
    if kind == "runner":
        hand = (-0.24, 0.4, 0.36)
        _arm(b, o, right, (-0.33, 0.25, 0.14), hand)
        _arm(b, o, left, (0.31, 0.24, 0.1), (0.2, 0.34, 0.33))
        # A machete. Its outline is (forward, up), so it is turned to face +z.
        b.profile("matte", BLACK, [(-0.06, -0.015), (0.06, -0.015), (0.06, 0.015), (-0.06, 0.015)],
                  0.022, hand, (0.9, pi, 0), bevel=0.005)
        b.profile("hard", "#b9bdc0", [(0.06, -0.018), (0.4, -0.028), (0.46, 0.012), (0.06, 0.018)],
                  0.005, hand, (0.9, pi, 0), bevel=0.0015)
        return
    grip = (-0.1, 0.455, 0.29)
    _arm(b, o, right, (-0.33, 0.27, 0.15), (-0.1, 0.41, 0.27))
    _arm(b, o, left, (0.15, 0.27, 0.27), (-0.075, 0.45, 0.5))
    gun = Builder(DETAIL)
    rifle(gun, gun)
    b.include(gun, grip, half_turn=True)


def _leg(o, side, kind):
    thigh, shin = Builder(DETAIL), Builder(DETAIL)
    thigh.limb("soft", o.cloth, (0, 0.02, 0), (0, -THIGH, 0), 0.094, 0.064)
    shin.limb("soft", o.cloth, (0, 0, 0), (0, -0.34, -0.012), 0.063, 0.05)
    shin.rounded("matte", o.gear, (0.09, 0.12, 0.04), (0, -0.005, 0.055), bevel=0.016)
    if side < 0 and kind != "runner":  # Holster
        thigh.rounded("matte", BLACK, (0.04, 0.17, 0.085), (-0.095, -0.17, 0.01), bevel=0.012)
        thigh.rounded("matte", GLOVE, (0.032, 0.07, 0.04), (-0.098, -0.07, -0.015), (0.3, 0, 0), bevel=0.008)
        thigh.box("matte", BLACK, (0.175, 0.025, 0.18), (-0.005, -0.2, 0))
    elif side > 0:
        thigh.rounded("matte", o.cloth, (0.035, 0.14, 0.12), (0.088, -0.21, 0), bevel=0.012)
    if kind == "brute":
        thigh.rounded("matte", o.gear, (0.13, 0.24, 0.04), (0, -0.2, 0.082), bevel=0.016)
        shin.rounded("matte", o.gear, (0.095, 0.25, 0.035), (0, -0.2, 0.05), bevel=0.014)
    # Boot
    shin.limb("matte", BLACK, (0, -0.3, -0.012), (0, -0.44, -0.012), 0.054, 0.05)
    shin.rounded("matte", BLACK, (0.098, 0.08, 0.255), (0, -0.46, 0.045), bevel=0.03)
    shin.rounded("matte", "#0f0f0f", (0.102, 0.022, 0.27), (0, -0.505, 0.045), bevel=0.008)
    for i in range(4):
        shin.box("matte", "#5a5346", (0.05, 0.005, 0.006), (0, -0.34 - i * 0.027, 0.041 + i * 0.002))
    return thigh, shin


def prototype(kind, surfaces):
    outfit = OUTFITS[kind]
    root = three.Group.new()
    upper = Builder(DETAIL)
    _torso(upper, kind, outfit)
    _head(upper, kind, outfit)
    _arms(upper, kind, outfit)
    top = upper.build(surfaces, shadow=True)
    top.name = "upper"
    top.position.y = HIP
    root.add(top)
    for side, tag in ((-1, "r"), (1, "l")):
        thigh, shin = (part.build(surfaces, shadow=True) for part in _leg(outfit, side, kind))
        thigh.name, shin.name = f"thigh_{tag}", f"shin_{tag}"
        thigh.position.set(side * 0.095, HIP - 0.005, 0)
        shin.position.y = -THIGH
        thigh.add(shin)
        root.add(thigh)
    scale = ENEMIES[kind].scale
    root.scale.set(scale * outfit.bulk, scale, scale * outfit.bulk)
    return root


class SoldierView:
    """The model for one enemy, kept in step with its simulation object."""

    FALL_TIME = 0.6
    REST_TIME = 4.0

    def __init__(self, model):
        self.root = model.clone()
        self.root.rotation.order = "YXZ"
        find = self.root.getObjectByName
        self.upper = find("upper")
        self.thighs = (find("thigh_l"), find("thigh_r"))
        self.shins = (find("shin_l"), find("shin_r"))
        self.stride = random.random() * 6
        self.gait = 0  # 0 standing, 1 in full stride
        self.flinch = 0
        self.lunge = 0
        self.fallen = 0
        self.fall_direction = -1

    def hit(self):
        self.flinch = 1

    def update(self, enemy, dt):
        speed = enemy.spec.speed
        self.gait += ((1 if enemy.moving else 0) - self.gait) * (1 - exp(-8 * dt))
        self.stride += dt * (3.2 + speed * 1.5)
        self.flinch *= exp(-9 * dt)
        self.lunge = max(0, self.lunge - dt * 3)
        reach = self.gait * (0.38 + speed * 0.075)
        for i, phase in enumerate((self.stride, self.stride + pi)):
            stance = (1 - self.gait) * (0.16 if i else -0.22)
            lift = max(0, cos(phase)) * reach * 1.5
            self.thighs[i].rotation.x = -sin(phase) * reach + stance - lift * 0.35
            self.shins[i].rotation.x = lift + 0.12
        lean = self.gait * speed * 0.035
        swing = sin(self.lunge * pi)
        self.upper.rotation.set(lean - self.flinch * 0.3 + swing * 0.5,
                                sin(self.stride) * 0.09 * self.gait - swing * 0.5, 0)
        drop = (1 - cos(reach * 0.8)) * 0.45 * (0.5 + 0.5 * cos(self.stride * 2))
        self.root.position.set(enemy.pos[0], -drop, enemy.pos[2])
        self.root.rotation.y = enemy.yaw

    def die(self):
        self.fall_direction = random.choice((-1, -1, 1))
        self.root.rotation.z = random.uniform(-0.15, 0.15)

    def fall(self, dt):
        """Advance the death animation. Returns False once the body should be removed."""
        self.fallen += dt
        t = min(1, self.fallen / self.FALL_TIME)
        self.root.rotation.x = self.fall_direction * t * t * (pi / 2)
        sink = max(0, self.fallen - self.REST_TIME) * 0.5
        self.root.position.y = 0.14 * t * t - sink
        for i in (0, 1):
            self.shins[i].rotation.x += ((0.5 if i else 0.15) - self.shins[i].rotation.x) * min(1, 8 * dt)
            self.thighs[i].rotation.x += ((-0.35 if i else 0.05) - self.thighs[i].rotation.x) * min(1, 8 * dt)
        self.upper.rotation.x *= 1 - min(1, 5 * dt)
        return sink < 0.5
