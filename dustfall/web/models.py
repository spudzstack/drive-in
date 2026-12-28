"""Enemy robots, pickups, bolts and the player's weapons, all built from primitives."""

from math import pi, sin

from ..config import ENEMIES
from .interop import js, mesh, three

ENEMY_COLORS = {
    "scout": ("#d8cfc0", "#ff5a2e"),
    "runner": ("#d9a02f", "#fff07a"),
    "brute": ("#5a3540", "#ff2e4d"),
}


class EnemyView:
    """The mesh for one enemy, kept in step with its simulation object."""

    def __init__(self, factory, kind):
        self.scale = ENEMIES[kind].scale
        self.root = factory.prototypes[kind].clone()
        self.root.scale.setScalar(self.scale)
        self.torso = self.root.getObjectByName("torso")
        self.torso.material = self.torso.material.clone()
        self.legs = [self.root.getObjectByName(n) for n in ("leg_l", "leg_r")]
        self.flash = 0
        self.lit = False
        self.stride = 0
        self.lunge = 0

    def update(self, enemy, dt):
        x, _, z = enemy.pos
        if enemy.moving:
            self.stride += dt * (4 + enemy.spec.speed * 2)
        swing = sin(self.stride) * 0.6
        self.legs[0].rotation.x = swing
        self.legs[1].rotation.x = -swing
        self.lunge = max(0, self.lunge - dt * 4)
        self.root.rotation.set(self.lunge * 0.5, enemy.yaw, 0, "YXZ")
        self.root.position.set(x, abs(swing) * 0.05, z)
        self.flash -= dt
        lit = self.flash > 0
        if lit != self.lit:
            self.lit = lit
            self.torso.material.emissive.set("#ff8855" if lit else "#000000")

    def dispose(self):
        self.torso.material.dispose()


class Models:
    def __init__(self):
        self.box = three.BoxGeometry.new(1, 1, 1)
        self.sphere = three.SphereGeometry.new(1, 16, 12)
        self.steel = three.MeshStandardMaterial.new(js(color="#39404a", roughness=0.5, metalness=0.5))
        self.dark = three.MeshStandardMaterial.new(js(color="#1c2026", roughness=0.6, metalness=0.4))
        self.prototypes = {kind: self._robot(*colors) for kind, colors in ENEMY_COLORS.items()}
        self.bolt_material = three.MeshBasicMaterial.new(js(color="#ff7a3c"))
        self.pickup_materials = {
            "health": three.MeshStandardMaterial.new(js(color="#5fd08a", emissive="#1f7a45")),
            "ammo": three.MeshStandardMaterial.new(js(color="#f0b040", emissive="#7a4a10")),
        }

    def _robot(self, shell_color, eye_color):
        shell = three.MeshStandardMaterial.new(js(color=shell_color, roughness=0.6, metalness=0.15))
        eye = three.MeshBasicMaterial.new(js(color=eye_color))
        root = three.Group.new()

        def part(geometry, material, position, scale, parent=root):
            m = mesh(geometry, material, position, scale, shadow=True)
            parent.add(m)
            return m

        part(self.box, shell, (0, 1.02, 0), (0.72, 0.62, 0.46)).name = "torso"
        part(self.box, self.dark, (0, 0.64, 0), (0.46, 0.2, 0.34))
        part(self.box, self.steel, (0, 1.06, -0.3), (0.44, 0.42, 0.18))
        part(self.sphere, self.steel, (0, 1.55, 0), (0.24, 0.23, 0.24))
        part(self.box, eye, (0, 1.57, 0.19), (0.3, 0.08, 0.12))
        for side, name in ((-1, "leg_l"), (1, "leg_r")):
            leg = three.Group.new()
            leg.name = name
            leg.position.set(side * 0.2, 0.62, 0)
            part(self.box, self.dark, (0, -0.28, 0), (0.17, 0.58, 0.2), leg)
            part(self.box, self.steel, (0, -0.57, 0.07), (0.22, 0.1, 0.36), leg)
            root.add(leg)
            part(self.box, self.steel, (side * 0.46, 1.02, 0.14), (0.16, 0.2, 0.62))
            part(self.box, eye, (side * 0.46, 1.02, 0.46), (0.08, 0.08, 0.04))
        return root

    def enemy(self, kind):
        return EnemyView(self, kind)

    def bolt(self):
        return mesh(self.sphere, self.bolt_material, scale=(0.11, 0.11, 0.11))

    def pickup(self, kind):
        root = three.Group.new()
        material = self.pickup_materials[kind]
        if kind == "health":
            root.add(mesh(self.box, material, scale=(0.5, 0.16, 0.16)))
            root.add(mesh(self.box, material, scale=(0.16, 0.5, 0.16)))
        else:
            root.add(mesh(self.box, material, scale=(0.5, 0.3, 0.3)))
            root.add(mesh(self.box, self.dark, (0, 0.05, 0), (0.12, 0.34, 0.34)))
        return root


class ViewModel:
    """The weapon in the player's hands, drawn over the world in its own scene."""

    # (material, position, size); -z points away from the player
    PARTS = {
        "pistol": [
            ("steel", (0, 0.03, -0.12), (0.055, 0.065, 0.32)),
            ("dark", (0, -0.075, 0.0), (0.048, 0.16, 0.075)),
            ("accent", (0, 0.075, -0.26), (0.012, 0.02, 0.02)),
        ],
        "rifle": [
            ("steel", (0, 0.02, -0.12), (0.065, 0.09, 0.42)),
            ("dark", (0, 0.03, -0.48), (0.035, 0.035, 0.34)),
            ("accent", (0, 0.03, -0.36), (0.075, 0.065, 0.12)),
            ("dark", (0, -0.12, -0.14), (0.045, 0.2, 0.08)),
            ("dark", (0, -0.08, 0.05), (0.045, 0.14, 0.06)),
            ("dark", (0, 0.095, -0.08), (0.035, 0.045, 0.14)),
            ("steel", (0, 0.0, 0.2), (0.05, 0.1, 0.24)),
        ],
        "shotgun": [
            ("steel", (0, 0.0, -0.05), (0.075, 0.1, 0.34)),
            ("dark", (-0.022, 0.035, -0.46), (0.04, 0.04, 0.56)),
            ("dark", (0.022, 0.035, -0.46), (0.04, 0.04, 0.56)),
            ("accent", (0, -0.025, -0.38), (0.085, 0.06, 0.2)),
            ("accent", (0, -0.03, 0.22), (0.055, 0.12, 0.26)),
        ],
    }
    MUZZLE = {"pistol": (0, 0.03, -0.32), "rifle": (0, 0.03, -0.7), "shotgun": (0, 0.035, -0.78)}

    def __init__(self, models):
        self.scene = three.Scene.new()
        self.camera = three.PerspectiveCamera.new(55, 1, 0.01, 10)
        self.scene.add(three.HemisphereLight.new("#cfe3ea", "#8a5238", 2.2))
        sun = three.DirectionalLight.new("#ffc48a", 2.6)
        sun.position.set(-2, 3, 1)
        self.scene.add(sun)

        accent = three.MeshStandardMaterial.new(js(color="#c9622f", roughness=0.7))
        materials = {"steel": models.steel, "dark": models.dark, "accent": accent}
        self.holder = three.Group.new()
        self.holder.scale.setScalar(0.62)
        self.scene.add(self.holder)
        self.guns = {}
        for weapon, parts in self.PARTS.items():
            gun = three.Group.new()
            for material, position, size in parts:
                gun.add(mesh(models.box, materials[material], position, size))
            gun.visible = False
            self.holder.add(gun)
            self.guns[weapon] = gun

        self.flash = mesh(models.sphere, three.MeshBasicMaterial.new(js(color="#ffd98a")))
        self.flash.visible = False
        self.holder.add(self.flash)
        self.flash_time = 0
        self.kick = 0
        self.lower = 1
        self.bob = 0
        self.current = None

    def show(self, weapon):
        for name, gun in self.guns.items():
            gun.visible = name == weapon
        self.current = weapon
        self.lower = 1

    def fired(self):
        self.kick = min(1.4, self.kick + (1.4 if self.current == "shotgun" else 0.6))
        self.flash_time = 0.045
        self.flash.position.set(*self.MUZZLE[self.current])

    def update(self, dt, speed, grounded, reloading):
        self.kick -= self.kick * min(1, 12 * dt)
        self.lower += ((1 if reloading else 0) - self.lower) * min(1, 10 * dt)
        if grounded:
            self.bob += dt * speed * 1.5
        sway = min(speed / 6, 1.4) * 0.012
        self.holder.position.set(
            0.16 + sin(self.bob) * sway,
            -0.15 - abs(sin(self.bob)) * sway - self.lower * 0.17,
            -0.42 + self.kick * 0.07,
        )
        self.holder.rotation.set(self.kick * 0.12 - self.lower * 0.7, 0.04, 0)
        self.flash_time -= dt
        self.flash.visible = self.flash_time > 0
        if self.flash.visible:
            self.flash.scale.set(0.05, 0.05, 0.12)
            self.flash.rotation.z = self.bob * 7 % pi
