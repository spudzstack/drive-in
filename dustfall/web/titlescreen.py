"""The scene behind the main menu: a zombie outside an old neon cinema, after rain."""

from math import atan, degrees, pi, sin

from pyodide.ffi import create_proxy

from .builder import Builder
from .cinema import TEAL
from .interop import js, mesh, three
from .zombies import LOOKS, ZombieView, prototype


class TitleScreen:
    def __init__(self, surfaces, cinema):
        self.scene = three.Scene.new()
        self.scene.background = three.Color.new("#04080c")
        self.scene.fog = three.Fog.new("#04080c", 13, 46)
        self.camera = three.PerspectiveCamera.new(42, 1, 0.1, 80)
        self.time = 0

        street = three.Group.new()
        cinema.position.set(4.3, 0, -6.5)
        cinema.rotation.y = -0.38
        street.add(cinema)
        street.add(self._surroundings(surfaces))
        self.scene.add(street)
        # Wet ground: a mirrored copy seen through dark, translucent tarmac
        mirror = street.clone()
        mirror.scale.y = -1
        self.scene.add(mirror)
        ground = mesh(three.PlaneGeometry.new(120, 120), three.MeshStandardMaterial.new(js(
            color="#0b0f12", roughness=0.5, metalness=0.2, transparent=True, opacity=0.86)))
        ground.rotation.x = -pi / 2
        self.scene.add(ground)

        def light(color, strength, reach, position):
            lamp = three.PointLight.new(color, strength, reach)
            lamp.position.set(*position)
            self.scene.add(lamp)
            return lamp

        self.neon = light(TEAL, 60, 22, (1.2, 5, -4))
        light("#ffb060", 70, 20, (4.2, 2.3, -4.2))
        light("#ff5030", 16, 12, (-5, 2.5, -2))
        self.scene.add(three.HemisphereLight.new("#2a4658", "#120a08", 0.5))

        self.zombie = self._silhouette(surfaces)
        self.scene.add(self.zombie.root)

    @staticmethod
    def _surroundings(surfaces):
        b = Builder(0.6)
        for x, z in ((-4.6, -7), (10.5, -4.5)):  # Street lamps
            b.limb("matte", "#101416", (x, 0, z), (x, 3, z), 0.07, 0.045)
            b.ball("glow", "#ffd9a0", (0.16, 0.22, 0.16), (x, 3.2, z))
            b.ball("matte", "#101416", (0.2, 0.07, 0.2), (x, 3.42, z))
        for x, z, h in ((-6.5, -8, 1), (-3, -13, 1.3), (12, -10, 1.2)):  # Bare trees
            def branch(a, angle, length, r, depth, lean):
                end = (a[0] + sin(angle) * length, a[1] + (1 - abs(angle) * 0.35) * length, a[2] + lean * length)
                b.limb("matte", "#0d0c0c", a, end, r, r * 0.6, 7, joints=False)
                if depth:
                    for turn in (-0.55, 0.12, 0.62):
                        branch(end, angle + turn, length * 0.66, r * 0.55, depth - 1, lean * -0.7 + turn * 0.2)
            branch((x, 0, z), 0.08, 1.9 * h, 0.16, 3, 0.05)
        for i, (x, w, h) in enumerate(((-9, 6, 5), (-3, 5, 6.5), (13, 7, 6))):  # Dark buildings
            b.box("matte", "#0c1115", (w, h, 3), (x, h / 2, -19 - i))
        for x, z, turn in ((-2.6, 0.3, 0.4), (-3.4, -1.5, 1.2), (1.7, 0.6, 0.2), (2.9, -0.8, 2)):  # Litter
            b.box("matte", "#4a4a44", (0.3, 0.008, 0.22), (x, 0.012, z), (0.06, turn, 0.05))
        return b.build(surfaces)

    @staticmethod
    def _silhouette(surfaces):
        model = prototype("walker", LOOKS["walker"][0], surfaces, detail=1.0)
        shade = three.MeshStandardMaterial.new(js(color="#0c0f11", roughness=0.75))
        glow = surfaces.materials["glow"]

        def darken(part):
            if getattr(part, "isMesh", False) and part.material.uuid != glow.uuid:
                part.material = shade

        visit = create_proxy(darken)
        model.traverse(visit)
        visit.destroy()
        view = ZombieView(model)
        view.tilt, view.gait, view.stride, view.limp = 0.05, 1, 0.9, 1
        view.root.position.set(0.12, 0, 2.75)
        view.root.rotation.y = -1.15  # Reaching towards the menu
        return view

    def resize(self, aspect):
        self.camera.aspect = aspect
        # Keep the same width of street in view on narrow windows
        self.camera.fov = max(42, degrees(2 * atan(0.62 / aspect)))
        self.camera.updateProjectionMatrix()

    def update(self, dt):
        self.time += dt
        t = self.time
        z = self.zombie
        z.stride = 0.9 + sin(t * 0.9) * 0.22  # Shifting its weight
        z.pose(dt, 0.55)
        self.neon.intensity = 60 * (0.35 if (t % 7.3) < 0.09 or 0.2 < (t % 7.3) < 0.26 else 1)
        self.camera.position.set(sin(t * 0.17) * 0.16, 1.25 + sin(t * 0.23) * 0.05, 6.4)
        self.camera.lookAt(0.35, 1.75, -3)
