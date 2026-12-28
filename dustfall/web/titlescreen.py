"""The scene behind the main menu: a zombie outside an old neon cinema, after rain."""

from math import atan, degrees, pi, sin

from pyodide.ffi import create_proxy

from .builder import Builder
from .interop import document, js, mesh, three
from .zombies import LOOKS, ZombieView, prototype

TEAL, AMBER, RED = "#35ffe0", "#ffc53a", "#ff3a24"


def _sign(width, height, paint):
    canvas = document.createElement("canvas")
    canvas.width, canvas.height = width, height
    paint(canvas.getContext("2d"), width, height)
    texture = three.CanvasTexture.new(canvas)
    texture.colorSpace = three.SRGBColorSpace
    texture.anisotropy = 8
    return three.MeshBasicMaterial.new(js(map=texture))


def _paint_marquee(ctx, w, h):
    glow = ctx.createRadialGradient(w / 2, h / 2, 20, w / 2, h / 2, w * 0.6)
    glow.addColorStop(0, "#fff0cf")
    glow.addColorStop(1, "#c08a62")
    ctx.fillStyle = glow
    ctx.fillRect(0, 0, w, h)
    ctx.fillStyle = "rgba(70,30,20,.45)"
    for i in range(1, 9):
        ctx.fillRect(0, i * h / 9, w, 3)
    ctx.textAlign, ctx.textBaseline = "center", "middle"
    for text, y, size, color in (("TONIGHT ONLY", 0.17, 58, "#7a1410"), ("DUSTFALL", 0.5, 128, "#a81410"),
                                 ("THE DEAD WALK", 0.84, 66, "#7a1410")):
        ctx.font = f"900 {size}px 'Arial Narrow', 'Liberation Sans Narrow', Impact, sans-serif"
        ctx.fillStyle = color
        ctx.fillText(text, w / 2, h * y, w * 0.92)


def _paint_tower(ctx, w, h):
    ctx.fillStyle = "#0a1416"
    ctx.fillRect(0, 0, w, h)
    ctx.textAlign, ctx.textBaseline = "center", "middle"
    ctx.font = "900 120px 'Arial Narrow', 'Liberation Sans Narrow', Impact, sans-serif"
    ctx.shadowColor, ctx.shadowBlur = "#18d8c0", 26
    for i, letter in enumerate("CINEMA"):
        ctx.strokeStyle, ctx.lineWidth = TEAL, 5
        ctx.strokeText(letter, w / 2, h * (i + 0.6) / 6.2)


def _paint_poster(hue):
    def paint(ctx, w, h):
        sky = ctx.createLinearGradient(0, 0, 0, h)
        sky.addColorStop(0, f"hsl({hue},55%,8%)")
        sky.addColorStop(1, f"hsl({hue},70%,30%)")
        ctx.fillStyle = sky
        ctx.fillRect(0, 0, w, h)
        ctx.fillStyle = f"hsl({hue + 30},80%,55%)"
        ctx.beginPath()
        ctx.arc(w * 0.5, h * 0.36, w * 0.24, 0, 2 * pi)
        ctx.fill()
        ctx.fillStyle = "#070606"
        ctx.beginPath()
        ctx.ellipse(w * 0.5, h * 0.42, w * 0.11, w * 0.14, 0, 0, 2 * pi)
        ctx.ellipse(w * 0.5, h * 0.82, w * 0.26, h * 0.27, 0, 0, 2 * pi)
        ctx.fill()
    return paint


class TitleScreen:
    def __init__(self, surfaces):
        self.scene = three.Scene.new()
        self.scene.background = three.Color.new("#04080c")
        self.scene.fog = three.Fog.new("#04080c", 13, 46)
        self.camera = three.PerspectiveCamera.new(42, 1, 0.1, 80)
        self.time = 0

        street = three.Group.new()
        street.add(self._cinema(surfaces))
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

    def _cinema(self, surfaces):
        b = Builder(0.7)

        def neon(color, points, r=0.03):
            for p, q in zip(points, points[1:]):
                b.limb("glow", color, p, q, r, r, 7, joints=False)

        # Building, recessed entrance and doors
        b.box("matte", "#33241f", (11, 7, 3), (0, 3.5, -3.6))
        b.box("matte", "#241815", (2, 3, 2.2), (-4.4, 1.5, -1.2))
        b.box("matte", "#241815", (2, 3, 2.2), (4.4, 1.5, -1.2))
        b.box("matte", "#4a2f22", (7, 0.12, 2.6), (0, 0.02, -1))
        for i in range(4):
            x = -2.4 + i * 1.6
            b.box("glow", "#3b1a0b", (1.3, 2.2, 0.04), (x, 1.15, -2.08))
            b.box("glow", "#7a3a14", (0.5, 1.5, 0.05), (x - 0.31, 1.25, -2.05))
            b.box("glow", "#7a3a14", (0.5, 1.5, 0.05), (x + 0.31, 1.25, -2.05))
            for j in range(4):
                b.box("matte", "#1b0f0a", (1.3, 0.05, 0.09), (x, 0.65 + j * 0.4, -2.04))
        b.rounded("matte", "#5b2f1c", (1.3, 1.05, 1), (0, 0.55, -0.7), bevel=0.1)  # Ticket booth
        b.box("glow", "#c4702a", (0.95, 0.75, 0.6), (0, 1.45, -0.75))
        b.rounded("matte", "#5b2f1c", (1.35, 0.16, 1.05), (0, 1.9, -0.7), bevel=0.05)

        # Marquee, with a wavy neon border and bulbs underneath
        b.rounded("matte", "#3a2a24", (7.2, 1.9, 2.4), (0, 3.95, -0.1), bevel=0.08)
        for y, bump in ((3.08, -1), (4.84, 1)):
            for shift in (0, 0.13):
                neon(AMBER, [(-3.6 + i * 0.15, y + bump * shift + 0.045 * sin(i * 1.3), 1.16) for i in range(49)])
        for x in (-3.72, 3.72):
            neon(TEAL, [(x, 2.7, 1.16), (x, 5.35, 1.1)], 0.045)
            s = 1 if x > 0 else -1
            neon(TEAL, [(x + s * 0.22 * (1 - (1 - t / 5) ** 2) , 2.7 - 0.09 * t, 1.16) for t in range(6)], 0.045)
        for row in range(4):
            for i in range(12):
                b.ball("glow", "#ffdf9a", (0.045, 0.045, 0.045), (-3.3 + i * 0.6, 2.96, 0.95 - row * 0.55), detail=8)

        # Tower
        b.box("matte", "#1c2628", (1.35, 6.2, 0.7), (-1.9, 7.9, -0.3))
        for x in (-2.62, -1.18):
            neon(TEAL, [(x, 4.95, 0.08), (x, 11, 0.08)], 0.04)
        for i in range(5):
            x = -0.8 + i * 0.26
            neon(AMBER, [(x, 4.95, -0.1), (x, 9.8 - i * 0.7, -0.1)], 0.028)
        for i in range(4):
            neon(AMBER, [(-0.95 + i * 0.12, 5.0 + i * 0.2, 0.3 - i * 0.05), (1.6 - i * 0.18, 5.0 + i * 0.2, 0.3 - i * 0.05)], 0.028)

        root = b.build(surfaces)
        plane = three.PlaneGeometry
        board = _sign(1024, 260, _paint_marquee)
        root.add(mesh(plane.new(6.9, 1.6), board, (0, 3.96, 1.12)))
        root.add(mesh(plane.new(1.2, 6), _sign(200, 1000, _paint_tower), (-1.9, 7.95, 0.07)))
        for i, x in enumerate((-4.85, -3.95, 3.95, 4.85)):
            root.add(mesh(plane.new(0.7, 1.05), _sign(140, 210, _paint_poster(i * 80 + 5)), (x, 1.6, -0.08)))
        root.position.set(4.3, 0, -6.5)
        root.rotation.y = -0.38
        return root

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
