"""Everything that can appear in the arena: zombies, acid and pickups."""

import random

from . import giant
from .builder import Builder, Surfaces
from .interop import js, mesh, three
from .zombies import ACID, DETAIL, LOOKS, ZombieView, prototype


class Models:
    def __init__(self, renderer, reflective=True):
        self.surfaces = Surfaces(renderer, reflective)
        self.zombies = {
            kind: [
                prototype(kind, look, self.surfaces, dress=giant.dress if kind == "projectionist" else None)
                for look in looks] for kind, looks in LOOKS.items()
        }
        for body, look in zip(self.zombies["projectionist"], LOOKS["projectionist"]):
            giant.fit(body, look, self.surfaces, DETAIL)
        self.pickups = {"health": self._medkit(), "ammo": self._ammo_can()}
        self.acid_shape = three.SphereGeometry.new(0.1, 10, 8)
        self.acid_material = three.MeshBasicMaterial.new(js(color=ACID))

    def enemy(self, kind):
        view = giant.GiantView if kind == "projectionist" else ZombieView
        return view(random.choice(self.zombies[kind]))

    def bolt(self, bolt):
        """A glob of acid, stretched along its flight path."""
        m = mesh(self.acid_shape, self.acid_material, bolt.pos, (1, 1, 2.2))
        m.lookAt(*(p + d for p, d in zip(bolt.pos, bolt.direction)))
        return m

    def pickup(self, kind):
        return self.pickups[kind].clone()

    def _medkit(self):
        b = Builder()
        b.rounded("matte", "#d8d4c8", (0.46, 0.3, 0.17), (0, 0, 0), bevel=0.03)
        b.box("matte", "#8d8a80", (0.465, 0.012, 0.175), (0, 0.04, 0))
        b.limb("matte", BLACK_HANDLE, (-0.07, 0.18, 0), (0.07, 0.18, 0), 0.012, 0.012, 8)
        for x in (-0.07, 0.07):
            b.limb("matte", BLACK_HANDLE, (x, 0.14, 0), (x, 0.18, 0), 0.012, 0.012, 8)
        for z in (-0.087, 0.087):
            b.box("glow", "#2fbf6b", (0.17, 0.055, 0.004), (0, -0.03, z))
            b.box("glow", "#2fbf6b", (0.055, 0.17, 0.004), (0, -0.03, z))
        return b.build(self.surfaces, shadow=True)

    def _ammo_can(self):
        b = Builder()
        b.rounded("matte", "#5c6040", (0.4, 0.27, 0.19), (0, -0.02, 0), bevel=0.014)
        b.rounded("matte", "#4b4f34", (0.42, 0.045, 0.205), (0, 0.125, 0), bevel=0.012)
        b.limb("hard", "#5a5e63", (-0.09, 0.17, 0), (0.09, 0.17, 0), 0.01, 0.01, 8)
        b.rounded("hard", "#5a5e63", (0.012, 0.13, 0.06), (0.206, 0.06, 0), bevel=0.004)
        for z in (-0.0965, 0.0965):
            b.box("glow", "#f0b040", (0.26, 0.045, 0.004), (0, 0.0, z))
        return b.build(self.surfaces, shadow=True)


BLACK_HANDLE = "#26282b"
