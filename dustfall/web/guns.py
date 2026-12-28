"""The pistol, rifle and shotgun, and the hands that hold them.

Side views use (forward, up) in metres, measured from the top of the grip.
"""

from math import pi, sin

from .builder import Builder
from .interop import document, js, three

STEEL = "#4a4e54"
BLACK = "#26282b"
POLYMER = "#1d1f21"
TAN = "#8a7355"
WOOD = "#6b3d20"
GLOVE = "#2d2b28"
PALM = "#4b4438"
SLEEVE = "#7c7458"
VOID = "#030303"

MUZZLE = {"pistol": (0.14, 0.034), "rifle": (0.575, 0.05), "shotgun": (0.6, 0.045)}


def _trigger(b, guard_front=0.066):
    f = guard_front
    b.profile("matte", POLYMER, [(0.0, 0.004), (f, 0.004), (f - 0.004, -0.03), (0.008, -0.034)],
              0.012, bevel=0.0015,
              hole=[(0.004, 0.0), (0.012, -0.029), (f - 0.008, -0.026), (f - 0.005, 0.0)])
    b.profile("hard", BLACK, [(0.026, 0.004), (0.034, 0.004), (0.036, -0.02), (0.029, -0.018)],
              0.006, bevel=0.001)


def pistol(b, action):
    b.profile("matte", POLYMER, [(-0.058, 0.004), (0.118, 0.004), (0.118, 0.018), (-0.06, 0.018)], 0.026)
    b.profile("matte", POLYMER, [(-0.05, 0.008), (0.006, 0.008), (-0.006, -0.05), (-0.014, -0.1),
                                 (-0.068, -0.1), (-0.054, -0.045)], 0.03, bevel=0.005)
    for i in range(7):  # Grip texture
        b.box("matte", "#141516", (0.0312, 0.003, 0.034), (0, -0.026 - i * 0.009, 0.029 + i * 0.0019))
    b.rounded("matte", BLACK, (0.031, 0.009, 0.058), (0, -0.103, 0.041), bevel=0.003)
    b.box("matte", "#121314", (0.02, 0.005, 0.03), (0, 0.003, -0.092))
    _trigger(b)
    b.barrel("hard", "#8b8f94", 0.0075, 0.1, 0.132, 0.036)
    b.barrel("glow", VOID, 0.0052, 0.12, 0.1325, 0.036)

    action.profile("hard", STEEL, [(-0.06, 0.019), (0.126, 0.019), (0.126, 0.043), (0.12, 0.05),
                                   (-0.058, 0.05), (-0.062, 0.045)], 0.027, bevel=0.0035)
    for i in range(6):  # Slide serrations
        action.box("hard", "#1c1e20", (0.0276, 0.022, 0.0022), (0, 0.034, 0.05 - i * 0.0055))
    action.box("hard", "#9a9ea3", (0.0276, 0.012, 0.034), (0.0004, 0.043, -0.03))
    action.box("matte", VOID, (0.006, 0.008, 0.007), (-0.0085, 0.054, 0.05))
    action.box("matte", VOID, (0.006, 0.008, 0.007), (0.0085, 0.054, 0.05))
    action.box("matte", VOID, (0.004, 0.008, 0.006), (0, 0.054, -0.116))
    action.box("glow", "#d8ffd0", (0.0025, 0.0025, 0.001), (0, 0.0555, -0.1125))


def rifle(b, action):
    # Receivers, magazine well and magazine
    b.profile("hard", BLACK, [(-0.075, 0.03), (0.13, 0.03), (0.13, 0.07), (-0.06, 0.07), (-0.075, 0.06)], 0.036)
    b.profile("hard", BLACK, [(-0.075, 0.0), (0.05, -0.002), (0.052, -0.035), (0.118, -0.035),
                              (0.122, 0.03), (-0.075, 0.03)], 0.031)
    b.profile("matte", TAN, [(0.057, -0.02), (0.112, -0.02), (0.116, -0.07), (0.126, -0.115),
                             (0.142, -0.155), (0.09, -0.172), (0.072, -0.12), (0.061, -0.07)], 0.024)
    fine = b.detail >= 1  # Small fittings are skipped on guns carried by enemies
    for i in range(4 if fine else 0):
        b.box("matte", "#6d5a41", (0.0255, 0.004, 0.044), (0, -0.075 - i * 0.02, -0.092 - i * 0.0055), (-0.18, 0, 0))
    b.profile("matte", POLYMER, [(-0.05, 0.004), (0.0, 0.004), (-0.012, -0.05), (-0.022, -0.098),
                                 (-0.068, -0.09), (-0.052, -0.04)], 0.028, bevel=0.006)
    _trigger(b, 0.056)
    b.box("matte", VOID, (0.002, 0.016, 0.055), (0.0178, 0.052, -0.045))
    b.barrel("hard", STEEL, 0.007, -0.085, -0.055, 0.046, 0.017, 8)
    b.rounded("hard", STEEL, (0.004, 0.006, 0.02), (-0.018, 0.018, 0.02), bevel=0.001)
    for u, y in ((-0.055, 0.012), (0.03, 0.012), (0.11, 0.02)) if fine else ():
        b.ball("hard", STEEL, (0.0172, 0.004, 0.004), (0, y, -u), detail=8)

    # Handguard, rail and barrel
    b.barrel("matte", TAN, 0.029, 0.13, 0.4, 0.047, sides=8)
    for i in range(5 if fine else 0):
        for side in (-1, 1):
            b.rounded("matte", VOID, (0.004, 0.011, 0.034), (side * 0.0262, 0.047, -0.165 - i * 0.049), bevel=0.0015)
    b.box("hard", BLACK, (0.017, 0.008, 0.46), (0, 0.075, -0.165))
    for i in range(38 if fine else 0):
        b.box("hard", "#303337", (0.021, 0.005, 0.0065), (0, 0.081, 0.058 - i * 0.012))
    b.barrel("hard", BLACK, 0.0085, 0.4, 0.53, 0.05)
    b.rounded("hard", BLACK, (0.02, 0.03, 0.022), (0, 0.055, -0.43), bevel=0.003)
    b.barrel("hard", STEEL, 0.0125, 0.525, 0.575, 0.05)
    for i in range(3):
        b.box("matte", VOID, (0.0256, 0.007, 0.006), (0, 0.05, -0.537 - i * 0.012))
    b.barrel("glow", VOID, 0.006, 0.56, 0.5755, 0.05)

    # Stock
    b.barrel("hard", BLACK, 0.0145, -0.24, -0.07, 0.045)
    b.profile("matte", POLYMER, [(-0.12, 0.066), (-0.29, 0.07), (-0.298, 0.06), (-0.298, -0.062),
                                 (-0.28, -0.066), (-0.262, -0.05), (-0.19, 0.012), (-0.12, 0.022)],
              0.036, bevel=0.006)
    b.rounded("matte", "#101112", (0.034, 0.135, 0.014), (0, 0.002, 0.303), bevel=0.004)

    # Red dot sight
    b.rounded("hard", BLACK, (0.026, 0.02, 0.05), (0, 0.092, -0.03), bevel=0.003)
    b.tube("hard", BLACK, 0.0185, 0.0158, 0.06, (0, 0.119, -0.03))
    b.barrel("hard", STEEL, 0.007, 0.02, 0.036, 0.119, 0.02, 10)
    b.ball("glow", "#ff2010", (0.0007, 0.0007, 0.0007), (0, 0.119, -0.03), detail=8)

    action.box("hard", "#a3a7ab", (0.0015, 0.013, 0.05), (0.0182, 0.053, -0.044))
    action.rounded("hard", STEEL, (0.05, 0.006, 0.012), (0, 0.066, 0.078), bevel=0.002)


def shotgun(b, action):
    b.profile("hard", BLACK, [(-0.05, 0.0), (0.13, 0.0), (0.13, 0.062), (-0.02, 0.062), (-0.05, 0.045)],
              0.037, bevel=0.005)
    b.box("matte", VOID, (0.002, 0.018, 0.065), (0.0183, 0.043, -0.07))
    b.box("hard", "#a3a7ab", (0.0024, 0.012, 0.058), (0.0184, 0.043, -0.07))
    _trigger(b)
    for u, y in ((-0.02, 0.015), (0.09, 0.012)):
        b.ball("hard", STEEL, (0.0195, 0.004, 0.004), (0, y, -u), detail=8)
    b.barrel("hard", STEEL, 0.0115, 0.13, 0.6, 0.045)
    b.barrel("glow", VOID, 0.0092, 0.58, 0.6005, 0.045)
    b.barrel("hard", BLACK, 0.0125, 0.13, 0.52, 0.017)
    b.barrel("hard", STEEL, 0.0145, 0.51, 0.535, 0.017)
    b.rounded("hard", BLACK, (0.03, 0.05, 0.016), (0, 0.031, -0.49), bevel=0.003)
    b.ball("hard", "#d9b25a", (0.003, 0.003, 0.003), (0, 0.059, -0.59), detail=8)
    b.profile("matte", WOOD, [(-0.045, 0.045), (-0.045, 0.002), (-0.075, -0.03), (-0.12, -0.04),
                              (-0.17, -0.036), (-0.36, -0.085), (-0.365, 0.03), (-0.15, 0.02),
                              (-0.09, 0.028)], 0.038, bevel=0.01)
    b.rounded("matte", "#181818", (0.036, 0.118, 0.018), (0, -0.027, 0.372), bevel=0.004)
    b.rounded("matte", POLYMER, (0.006, 0.05, 0.1), (-0.021, 0.028, -0.045), bevel=0.002)
    for i in range(4):  # Spare shells
        z = -0.012 - i * 0.023
        b.limb("matte", "#a32a1c", (-0.031, 0.012, z), (-0.031, 0.058, z), 0.0098, 0.0098, 10, joints=False)
        b.limb("hard", "#d9a94a", (-0.031, 0.0, z), (-0.031, 0.013, z), 0.0104, 0.0104, 10, joints=False)

    action.barrel("matte", WOOD, 0.0235, 0.24, 0.4, 0.017, sides=14)
    for i in range(9):
        action.barrel("matte", "#4d2a14", 0.0246, 0.254 + i * 0.016, 0.259 + i * 0.016, 0.017, sides=14)


GUNS = {"pistol": pistol, "rifle": rifle, "shotgun": shotgun}


def trigger_hand(b, forward=0.0, y=0.0):
    """The right hand, wrapped around a grip, with its forearm."""
    z = -forward

    def p(px, py, pz):
        return (px, py + y, pz + z)

    b.ball("glove", GLOVE, (0.021, 0.042, 0.034), p(0.021, -0.042, 0.036), (0.2, 0, 0))
    b.ball("glove", PALM, (0.019, 0.034, 0.016), p(0.012, -0.036, 0.062), (0.2, 0, 0))
    for i in range(3):
        fy, fz = -0.03 - i * 0.02, 0.002 + i * 0.0045
        b.limb("glove", GLOVE, p(0.029, fy, fz + 0.022), p(0.021, fy, fz - 0.017), 0.0105, 0.0098, 8)
        b.limb("glove", GLOVE, p(0.021, fy, fz - 0.017), p(-0.014, fy - 0.001, fz - 0.014), 0.0098, 0.009, 8)
        b.limb("glove", GLOVE, p(-0.014, fy - 0.001, fz - 0.014), p(-0.022, fy - 0.002, fz + 0.006), 0.009, 0.008, 8)
        b.ball("matte", BLACK, (0.007, 0.009, 0.01), p(0.034, fy, fz + 0.016), detail=8)
    b.limb("glove", GLOVE, p(0.026, -0.008, 0.018), p(0.021, -0.008, -0.016), 0.01, 0.009, 8)
    b.limb("glove", GLOVE, p(0.021, -0.008, -0.016), p(0.004, -0.011, -0.027), 0.009, 0.008, 8)
    b.limb("glove", GLOVE, p(0.01, -0.004, 0.062), p(-0.019, -0.002, 0.04), 0.0112, 0.0092, 8)
    b.limb("glove", GLOVE, p(-0.019, -0.002, 0.04), p(-0.022, -0.006, 0.014), 0.0092, 0.0078, 8)
    wrist, elbow = p(0.026, -0.058, 0.072), p(0.13, -0.24, 0.34)
    _forearm(b, wrist, elbow)


def support_hand(b, forward, y, radius):
    """The left hand, cupping a handguard from below, with its forearm."""
    r = radius
    b.ball("glove", GLOVE, (0.036, 0.019, 0.047), (-0.01, y - r - 0.012, -forward + 0.005), (0, 0, -0.35))
    for i in range(4):
        z = -forward + 0.032 - i * 0.021
        b.limb("glove", GLOVE, (0.004, y - r - 0.013, z), (r + 0.008, y - r * 0.6, z - 0.004), 0.0108, 0.0098, 8)
        b.limb("glove", GLOVE, (r + 0.008, y - r * 0.6, z - 0.004), (r + 0.005, y + r * 0.4, z - 0.006), 0.0098, 0.0085, 8)
    b.limb("glove", GLOVE, (-0.03, y - r - 0.004, -forward + 0.03), (-r - 0.009, y - 0.004, -forward + 0.006), 0.0122, 0.0098, 8)
    b.limb("glove", GLOVE, (-r - 0.009, y - 0.004, -forward + 0.006), (-r - 0.006, y + 0.007, -forward - 0.02), 0.0098, 0.0082, 8)
    _forearm(b, (-0.034, y - r - 0.03, -forward + 0.055), (-0.2, y - 0.27, -forward + 0.33))


def _forearm(b, wrist, elbow):
    def along(t):
        return tuple(w + (e - w) * t for w, e in zip(wrist, elbow))

    b.limb("glove", GLOVE, wrist, along(0.16), 0.027, 0.033)
    b.limb("matte", BLACK, along(0.13), along(0.18), 0.0345, 0.0355)
    b.limb("soft", SLEEVE, along(0.2), along(1), 0.037, 0.055)
    b.limb("soft", "#686148", along(0.19), along(0.23), 0.0385, 0.039)


class ViewModel:
    """The weapon in the player's hands, drawn over the world in its own scene."""

    # Where the grip sits, relative to the camera
    HOLD = {"pistol": (0.085, -0.125, -0.47), "rifle": (0.105, -0.165, -0.3), "shotgun": (0.105, -0.145, -0.34)}

    # The same when aiming, with the sights on the centre of the screen: (height, distance, pitch)
    AIM = {"pistol": (-0.0575, -0.36, 0), "rifle": (-0.119, -0.15, 0), "shotgun": (-0.073, -0.3, 0.0237)}

    def __init__(self, surfaces):
        self.scene = three.Scene.new()
        self.camera = three.PerspectiveCamera.new(55, 1, 0.01, 10)
        self.scene.add(three.HemisphereLight.new("#cfe3ea", "#8a5238", 1.5))
        sun = three.DirectionalLight.new("#ffc48a", 3.2)
        sun.position.set(-2, 3, 1.5)
        self.scene.add(sun)

        self.holder = three.Group.new()
        self.scene.add(self.holder)
        self.guns, self.actions = {}, {}
        for name, assemble in GUNS.items():
            body, action = Builder(), Builder()
            assemble(body, action)
            if name == "pistol":
                trigger_hand(body)
                support_hand(body, -0.018, -0.045, 0.024)
            elif name == "rifle":
                trigger_hand(body)
                support_hand(body, 0.27, 0.047, 0.029)
            else:
                trigger_hand(body, -0.055, 0.015)
                support_hand(action, 0.32, 0.017, 0.025)  # Moves with the pump
            gun = body.build(surfaces)
            self.actions[name] = action.build(surfaces)
            gun.add(self.actions[name])
            gun.visible = False
            self.holder.add(gun)
            self.guns[name] = gun

        self.flash = three.Mesh.new(three.PlaneGeometry.new(0.26, 0.26), three.MeshBasicMaterial.new(js(
            map=_flash_texture(), transparent=True, blending=three.AdditiveBlending, depthWrite=False)))
        self.flash.visible = False
        self.holder.add(self.flash)
        self.flash_time = 0
        self.since_shot = 9
        self.kick = 0
        self.lower = 1
        self.reload_tilt = 0
        self.bob = 0
        self.current = None

    def show(self, weapon):
        for name, gun in self.guns.items():
            gun.visible = name == weapon
        self.current = weapon
        self.lower = 1
        self.since_shot = 9

    def fired(self):
        self.kick = min(1.4, self.kick + (1.4 if self.current == "shotgun" else 0.6))
        self.flash_time = 0.045
        self.since_shot = 0
        forward, y = MUZZLE[self.current]
        self.flash.position.set(0, y, -forward - 0.02)
        self.flash.rotation.z = self.bob * 7 + self.kick * 5

    def _action_travel(self):
        """How far back the slide, bolt or pump is, in metres."""
        t = self.since_shot
        if self.current == "shotgun":
            return 0.085 * sin((t - 0.22) / 0.42 * pi) if 0.22 < t < 0.64 else 0
        length = 0.036 if self.current == "pistol" else 0.03
        return length * max(0, 1 - t / 0.09)

    def update(self, dt, speed, grounded, reloading, sights):
        self.since_shot += dt
        self.kick -= self.kick * min(1, 12 * dt)
        self.lower += (0 - self.lower) * min(1, 10 * dt)
        self.reload_tilt += ((1 if reloading else 0) - self.reload_tilt) * min(1, 9 * dt)
        if grounded:
            self.bob += dt * speed * 1.5
        s = sights * sights * (3 - 2 * sights)  # Ease in and out
        hip = 1 - s
        sway = min(speed / 6, 1.4) * 0.009 * (1 - 0.9 * s)
        x, y, z = self.HOLD[self.current]
        aim_y, aim_z, aim_pitch = self.AIM[self.current]
        x, y, z = x * hip, y * hip + aim_y * s, z * hip + aim_z * s
        tilt = self.reload_tilt
        self.holder.position.set(
            x + sin(self.bob) * sway,
            y - abs(sin(self.bob)) * sway - self.lower * 0.2 - tilt * 0.05,
            z + self.kick * 0.045,
        )
        self.holder.rotation.set(
            self.kick * 0.07 * (1 - 0.85 * s) - self.lower * 0.7 + tilt * 0.25 + aim_pitch * s,
            0.05 * hip + tilt * 0.2, -tilt * 0.5)
        self.flash.scale.setScalar(1 - 0.5 * s)
        self.actions[self.current].position.z = self._action_travel()
        self.flash_time -= dt
        self.flash.visible = self.flash_time > 0


def _flash_texture():
    canvas = document.createElement("canvas")
    canvas.width = canvas.height = 128
    ctx = canvas.getContext("2d")
    ctx.translate(64, 64)
    for i in range(7):
        ctx.rotate(2 * pi / 7)
        reach = 60 if i % 2 else 40
        ray = ctx.createLinearGradient(0, 0, reach, 0)
        ray.addColorStop(0, "rgba(255,220,140,.9)")
        ray.addColorStop(1, "rgba(255,110,20,0)")
        ctx.fillStyle = ray
        ctx.beginPath()
        ctx.moveTo(0, -9)
        ctx.lineTo(reach, 0)
        ctx.lineTo(0, 9)
        ctx.fill()
    core = ctx.createRadialGradient(0, 0, 0, 0, 0, 30)
    core.addColorStop(0, "rgba(255,255,235,1)")
    core.addColorStop(0.4, "rgba(255,200,100,.7)")
    core.addColorStop(1, "rgba(255,120,30,0)")
    ctx.fillStyle = core
    ctx.fillRect(-64, -64, 128, 128)
    texture = three.CanvasTexture.new(canvas)
    texture.colorSpace = three.SRGBColorSpace
    return texture
