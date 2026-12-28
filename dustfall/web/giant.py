"""The Projectionist's body, and the shockwave and beam he fights with."""

import random
from math import cos, exp, hypot, pi, sin

from .. import config as cfg
from .builder import Builder
from .interop import js, mesh, three
from .zombies import BONE, BRASS, DARK, HIP, STEEL, WOUND, ZombieView

IRON = "#3f4348"
LAMP = "#ffe2a0"


def dress(b, o):
    """The projector built into his chest, film reels on his back and a caged head."""
    b.rounded("matte", "#2a2320", (0.3, 0.3, 0.05), (0, 0.27, 0.115), bevel=0.015)  # Apron
    b.rounded("cloth", "#3a2f28", (0.27, 0.36, 0.03), (0, -0.12, 0.125), (0.08, 0, 0), 0.01)
    b.tube("hard", STEEL, 0.115, 0.078, 0.07, (0, 0.3, 0.15))
    b.tube("hard", BRASS, 0.09, 0.076, 0.03, (0, 0.3, 0.19))
    for i in range(8):  # Rivets
        a = i * pi / 4
        b.ball("hard", IRON, (0.011, 0.011, 0.011), (0.1 * cos(a), 0.3 + 0.1 * sin(a), 0.187), detail=7)
    for side in (-1, 1):
        b.limb("matte", DARK, (side * 0.12, 0.49, 0.06), (side * 0.1, 0.38, 0.14), 0.018, 0.018, 7)
        b.limb("matte", BONE, (side * 0.11, 0.3, 0.14), (side * 0.175, 0.27, 0.07), 0.012, 0.007, 6)
        b.limb("matte", BONE, (side * 0.1, 0.24, 0.14), (side * 0.17, 0.2, 0.07), 0.012, 0.007, 6)
        # Reels, with film trailing from them
        x, y, z = side * 0.17, 0.62 + (0.06 if side > 0 else 0), -0.2
        b.tube("hard", "#565b61", 0.17, 0.145, 0.05, (x, y, z), 24)
        b.tube("matte", "#1a1410", 0.145, 0.06, 0.035, (x, y, z), 24)
        b.tube("hard", "#565b61", 0.06, 0.02, 0.05, (x, y, z), 14)
        for i in range(3):
            a = i * 2 * pi / 3 + side
            b.limb("hard", "#565b61", (x + 0.05 * cos(a), y + 0.05 * sin(a), z + 0.024),
                   (x + 0.155 * cos(a), y + 0.155 * sin(a), z + 0.024), 0.013, 0.013, 6)
        b.limb("hard", IRON, (side * 0.08, 0.45, -0.12), (x, y, z), 0.022, 0.018, 7)
        last = (x + side * 0.15, y - 0.05, z)
        for i in range(1, 7):
            spot = (x + side * (0.15 + 0.05 * sin(i * 1.3)), y - 0.05 - i * 0.13, z - 0.04 * cos(i))
            b.limb("matte", "#1a1410", last, spot, 0.012, 0.012, 5)
            last = spot
        # Bolted cage around the jaw
        b.limb("hard", STEEL, (side * 0.1, 0.78, 0.04), (side * 0.092, 0.58, 0.07), 0.01, 0.01, 6)
        b.limb("hard", STEEL, (side * 0.092, 0.6, 0.07), (side * 0.03, 0.555, 0.15), 0.01, 0.01, 6)
        b.limb("hard", IRON, (side * 0.09, 0.7, 0.04), (side * 0.15, 0.71, 0.04), 0.017, 0.017, 7)
    b.limb("hard", STEEL, (-0.1, 0.78, 0.04), (0.1, 0.78, 0.04), 0.01, 0.01, 6)
    # A lens where one eye was
    b.tube("hard", IRON, 0.036, 0.024, 0.05, (0.034, 0.69, 0.145), 14)
    b.ball("glow", "#ff6a3a", (0.024, 0.024, 0.008), (0.034, 0.69, 0.155), detail=10)


def lamp_parts(detail):
    """The lamp itself, and the shutter that hides it."""
    lamp, shutter = Builder(detail), Builder(detail)
    lamp.ball("glow", LAMP, (0.078, 0.078, 0.04), (0, 0, 0), detail=18)
    for i in range(5):
        shutter.rounded("hard", "#4a4f55", (0.16, 0.034, 0.012), (0, -0.068 + i * 0.034, 0), (0.35, 0, 0), 0.004)
    return lamp, shutter


def back_arm(detail, o, side):
    """One of the arms bolted to his back: blades on his right, a spiked fist on his left."""
    b = Builder(detail)
    elbow, wrist = (side * 0.36, 0.5, 0.02), (side * 0.42, 0.36, 0.5)
    b.limb("matte", o.skin, (0, 0, 0), elbow, 0.07, 0.055)
    b.limb("matte", o.skin, elbow, wrist, 0.056, 0.042)
    b.limb("matte", BONE, elbow, (elbow[0] + side * 0.03, elbow[1] + 0.13, elbow[2] - 0.08), 0.026, 0.008, 6)
    b.ball("matte", WOUND, (0.05, 0.05, 0.09), tuple((p + q) / 2 + d for p, q, d in zip(elbow, wrist, (0, 0.025, 0))))
    for a, c, t, r in (((0, 0, 0), elbow, 0.3, 0.075), ((0, 0, 0), elbow, 0.75, 0.067), (elbow, wrist, 0.3, 0.06), (elbow, wrist, 0.85, 0.053)):
        x, y, z = (p + (q - p) * t for p, q in zip(a, c))
        b.ball("hard", STEEL, (r, r * 0.55, r), (x, y, z), detail=10)
        b.limb("hard", IRON, (x - r - 0.03, y, z), (x + r + 0.03, y, z), 0.013, 0.013, 6)
    x, y, z = wrist
    b.ball("matte", o.skin, (0.07, 0.06, 0.08), (x, y - 0.02, z + 0.04))
    if side < 0:
        for i in range(4):  # Long curved blades
            bx, last = x + (i - 1.5) * 0.045, None
            for j in range(7):
                a = j * 0.24
                spot = (bx + (i - 1.5) * 0.012 * j, y - 0.03 - 0.4 * sin(a) * (1 - abs(i - 1.5) * 0.08), z + 0.08 + 0.22 * (1 - cos(a)) * -1 + 0.09 * sin(a * 2))
                if last:
                    b.limb("hard", "#a4aab0", last, spot, 0.018 - j * 0.0022, 0.0158 - j * 0.0022, 6)
                last = spot
    else:
        b.ball("matte", o.skin, (0.1, 0.095, 0.1), (x, y - 0.05, z + 0.09))
        for i in range(4):
            b.ball("matte", o.skin, (0.03, 0.05, 0.035), (x + (i - 1.5) * 0.048, y - 0.06, z + 0.18), detail=9)
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0.7, 0.7, 0.3), (-0.7, 0.7, 0.3),
                           (0.7, -0.7, 0.3), (-0.7, -0.7, 0.3), (0, 0, 1), (0.5, 0.3, 0.9), (-0.5, -0.3, 0.9)):
            c = (x, y - 0.05, z + 0.09)
            b.limb("hard", "#8b9197", tuple(p + d * 0.07 for p, d in zip(c, (dx, dy, dz))),
                   tuple(p + d * 0.25 for p, d in zip(c, (dx, dy, dz))), 0.021, 0.003, 6)
    return b


def fit(root, look, surfaces, detail):
    """Add the parts that move by themselves to a finished zombie body."""
    upper = root.getObjectByName("upper")
    for name, part, z in zip(("lamp", "shutter"), lamp_parts(detail), (0.165, 0.2)):
        group = part.build(surfaces)
        group.name = name
        group.position.set(0, 0.3, z)
        upper.add(group)
    for side, name in ((-1, "blade"), (1, "fist")):
        arm = back_arm(detail, look, side).build(surfaces, shadow=True)
        arm.name = name
        arm.position.set(side * 0.17, 0.44, -0.1)
        upper.add(arm)


class GiantView(ZombieView):
    def __init__(self, model):
        super().__init__(model)
        find = self.root.getObjectByName
        self.back = {"blade": find("blade"), "fist": find("fist")}
        self.lamp, self.shutter = find("lamp"), find("shutter")
        self.tilt = 0
        self.lean = 0
        self.falling = []  # [arm, downward speed]
        self.boss = None  # Set by the app

    def attack(self):
        pass  # `update` follows the boss's own states instead

    def update(self, enemy, dt):
        boss = self.boss
        if not boss:
            return
        self.gait += ((1 if enemy.moving else 0) - self.gait) * (1 - exp(-6 * dt))
        self.stride += dt * 3.6
        self.flinch *= exp(-9 * dt)
        self.flinch = min(self.flinch, 0.25)
        self.pose(dt, self.gait * 0.42)

        state, t = boss.state, boss.timer
        lean, blade, fist, rate = 0.12, (0, 0), (0, 0), 7  # Arms as (raise, swing)
        if state == "slam":
            lean, fist = -0.22, (-1.15 * min(1, t / (cfg.SLAM_WINDUP * 0.7)), 0)
        elif state == "open":
            tired = t > 0.5
            lean, fist, rate = 0.3 if tired else 0.5, (0.35 if tired else 1.25, -0.3), 5 if tired else 26
        elif state == "sweep":
            strike = t > cfg.SWEEP_WINDUP * 0.72
            blade, rate = ((0.75, 1.5) if strike else (-0.35, -0.8)), 24 if strike else 9
        elif boss.exposed:
            lean, blade, fist = -0.08, (-0.5, -0.5), (-0.5, 0.5)
        blend = 1 - exp(-rate * dt)
        self.lean += (lean - self.lean) * blend
        self.upper.rotation.x = self.lean - self.flinch * 0.3 + sin(self.time * 1.7) * 0.03
        for name, goal in (("blade", blade), ("fist", fist)):
            arm = self.back[name]
            if name in boss.arms:
                arm.rotation.x += (goal[0] + sin(self.time * 1.3 + len(name)) * 0.06 - arm.rotation.x) * blend
                arm.rotation.y += (goal[1] - arm.rotation.y) * blend
            elif arm.visible and all(arm is not f[0] for f in self.falling):
                self.falling.append([arm, -1.5])
        for piece in self.falling:
            piece[1] += 9 * dt
            piece[0].position.y -= piece[1] * dt
            piece[0].rotation.z += 2.5 * dt
            if piece[0].position.y < -1.5:
                piece[0].visible = False
        self.falling = [f for f in self.falling if f[0].visible]

        # The shutter slides up, and the lamp swells as it warms up
        up = 0.13 if boss.exposed else 0
        self.shutter.position.y += (0.3 + up - self.shutter.position.y) * (1 - exp(-14 * dt))
        heat = 1.25 if state == "beam" else 1 + 0.25 * t / cfg.BEAM_CHARGE if state == "charge" else 0.85
        self.lamp.scale.setScalar(heat * random.uniform(0.94, 1.06))

        # He climbs over the wall: up behind it, then down
        climb = max(0, enemy.rising) / cfg.PROJECTIONIST_CLIMB
        height = 5.4 * sin(min(1, climb * 1.35) * pi / 2) if climb else 0
        self.root.position.set(enemy.pos[0], self.root.position.y + height, enemy.pos[2] - 5.5 * climb)
        self.root.rotation.y = enemy.yaw
        if climb:
            for arm in self.arms:
                arm.rotation.x = -1.2 * climb

    def die(self):
        super().die()
        self.lamp.visible = False
        self.fall_direction = 1


class GiantEffects:
    """The shockwave on the ground and the beam from the lamp."""

    def __init__(self, scene):
        def glow(geometry, color, opacity):
            m = mesh(geometry, three.MeshBasicMaterial.new(js(
                color=color, transparent=True, opacity=opacity, depthWrite=False, side=three.DoubleSide,
                blending=three.AdditiveBlending, fog=False)))
            m.visible = False
            m.frustumCulled = False
            scene.add(m)
            return m

        wave = three.CylinderGeometry.new(1, 1.0, 1, 64, 1, True)
        wave.translate(0, 0.5, 0)
        self.ring = [glow(wave, "#ff8a3c", 0.5), glow(three.RingGeometry.new(0.86, 1, 64), "#ffb060", 0.55)]
        self.ring[1].rotation.x = -pi / 2
        self.ring[1].position.y = 0.04
        ray = three.CylinderGeometry.new(1, 0.45, 1, 18, 1, True)  # Wider at the far end
        ray.rotateX(pi / 2)
        self.rays = [(glow(ray, "#ffb347", 0.2), 0.36), (glow(ray, "#fff0c0", 0.6), 0.11)]
        self.spot = glow(three.SphereGeometry.new(1, 16, 10), "#ffd27a", 0.6)

    def update(self, boss):
        ring = getattr(boss, "ring", None)
        for m in self.ring:
            m.visible = bool(ring)
        if ring:
            x, z, radius, _ = ring
            fade = max(0.05, 1 - radius / (cfg.SLAM_RANGE + 2))
            wall, floor = self.ring
            wall.position.set(x, 0, z)
            wall.scale.set(radius, 0.35, radius)
            floor.position.set(x, 0.04, z)
            floor.scale.set(radius, radius, 1)
            wall.material.opacity, floor.material.opacity = 0.12 + 0.2 * fade, 0.2 + 0.35 * fade
        beam = getattr(boss, "beam", None)
        for m, _ in self.rays:
            m.visible = bool(beam)
        self.spot.visible = bool(beam)
        if beam:
            start, end = beam
            length = hypot(*(q - p for p, q in zip(start, end))) or 0.01
            for m, width in self.rays:
                width *= random.uniform(0.85, 1.15)
                m.position.set(*((p + q) / 2 for p, q in zip(start, end)))
                m.scale.set(width, width, length)
                m.lookAt(*end)
            self.spot.position.set(*end)
            self.spot.scale.setScalar(random.uniform(0.45, 0.6))
