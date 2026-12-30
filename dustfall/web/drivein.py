"""The drive-in: cars, diner, movie screen and everything else standing in the lot."""

import random
from math import atan2, cos, pi, sin

from .. import arena
from .builder import Builder
from .interop import js, mesh, three
from .signs import AMBER, TEAL, paint_poster, painted

NEON = "#ff4a4a"
CHROME = "#c9ced2"
TYRE = "#17181a"
CREAM = "#d9cba4"
DARK = "#121416"
RUST = "#6e3f27"
STEEL = "#6b7076"
PAINTS = ["#b3161c", "#1f7f86", "#d8922c", "#8c1a50", "#e0d6bd", "#2f4f93", "#4f8a4a", "#26262b"]
FONT = "'Arial Narrow', 'Liberation Sans Narrow', Impact, sans-serif"
SCREEN = (0, 11.6, -30)
FILM_TIME = 8  # seconds each picture stays on the screen


# ---- the movie ----------------------------------------------------------

def _write(ctx, text, x, y, size, color, width=960):
    ctx.font = f"900 {size}px {FONT}"
    ctx.fillStyle = color
    ctx.fillText(text, x, y, width)


def _old_film(ctx, w, h, seed):
    """Scratches, dust and dark corners."""
    rng = random.Random(seed)
    for _ in range(26):
        ctx.fillStyle = f"rgba({rng.choice(('255,255,255', '20,16,10'))},{rng.uniform(.08, .3):.2f})"
        ctx.fillRect(rng.random() * w, rng.random() * h * 0.5, rng.uniform(1, 2.5), rng.uniform(40, h * 0.6))
    for _ in range(90):
        ctx.fillStyle = "rgba(20,14,8,.35)"
        ctx.fillRect(rng.random() * w, rng.random() * h, rng.uniform(1, 6), rng.uniform(1, 5))
    edge = ctx.createRadialGradient(w / 2, h / 2, h * 0.4, w / 2, h / 2, w * 0.62)
    edge.addColorStop(0, "rgba(10,8,14,0)")
    edge.addColorStop(1, "rgba(10,8,14,.75)")
    ctx.fillStyle = edge
    ctx.fillRect(0, 0, w, h)


def _sky(ctx, w, h, top, bottom):
    sky = ctx.createLinearGradient(0, 0, 0, h)
    sky.addColorStop(0, top)
    sky.addColorStop(1, bottom)
    ctx.fillStyle = sky
    ctx.fillRect(0, 0, w, h)


def _ghoul(ctx, x, y, s, color, eyes):
    """A figure rising with both claws up, `s` pixels from chin to brow."""
    ctx.strokeStyle = ctx.fillStyle = color
    ctx.lineCap = ctx.lineJoin = "round"

    def oval(cx, cy, rx, ry, turn=0):
        ctx.beginPath()
        ctx.ellipse(x + cx * s, y + cy * s, rx * s, ry * s, turn, 0, 2 * pi)
        ctx.fill()

    oval(0, 2.2, 1.15, 1.5)
    oval(0, 1.15, 0.95, 0.4)
    oval(0, 0, 0.42, 0.56)
    for side in (-1, 1):
        ctx.lineWidth = 0.36 * s
        ctx.beginPath()
        ctx.moveTo(x + side * 0.8 * s, y + 1.2 * s)
        ctx.lineTo(x + side * 1.7 * s, y + 0.85 * s)
        ctx.lineTo(x + side * 2.05 * s, y - 0.25 * s)
        ctx.stroke()
        oval(side * 2.08, -0.35, 0.22, 0.26)
        for i in range(5):  # Claws
            a = -pi / 2 + (i - 2) * 0.42 + side * 0.15
            ctx.lineWidth = 0.1 * s
            ctx.beginPath()
            ctx.moveTo(x + side * 2.08 * s + cos(a) * 0.15 * s, y - 0.4 * s + sin(a) * 0.15 * s)
            ctx.lineTo(x + side * 2.08 * s + cos(a) * 0.72 * s, y - 0.4 * s + sin(a) * 0.72 * s)
            ctx.stroke()
    for i in range(9):  # Wild hair
        a = -pi / 2 + (i - 4) * 0.3
        ctx.lineWidth = 0.12 * s
        ctx.beginPath()
        ctx.moveTo(x + cos(a) * 0.35 * s, y + sin(a) * 0.45 * s)
        ctx.lineTo(x + cos(a) * 0.62 * s, y + sin(a) * 0.8 * s)
        ctx.stroke()
    ctx.fillStyle = eyes
    oval(-0.17, -0.1, 0.1, 0.075, 0.35)
    oval(0.17, -0.1, 0.1, 0.075, -0.35)
    oval(0, 0.29, 0.16, 0.2)


def _feature(ctx, w, h):
    _sky(ctx, w, h, "#7fa6b8", "#e9e2c0")
    for i in range(30):  # Rays bursting from behind him
        a = i * pi / 15
        ctx.fillStyle = "rgba(255,246,205,.4)"
        ctx.beginPath()
        ctx.moveTo(w / 2, h * 0.5)
        ctx.lineTo(w / 2 + cos(a) * w, h * 0.5 + sin(a) * w)
        ctx.lineTo(w / 2 + cos(a + 0.09) * w, h * 0.5 + sin(a + 0.09) * w)
        ctx.fill()
    for i, (x, size) in enumerate(((90, 40), (215, 52), (820, 52), (945, 38))):
        _ghoul(ctx, x, h * (0.68 + 0.05 * (i % 2)), size, "#5d6f74", "#c9d2bd")
    _ghoul(ctx, w / 2, h * 0.4, 125, "#15161c", "#f3e7b2")


def _title_card(ctx, w, h):
    _sky(ctx, w, h, "#260508", "#8f1d10")
    _ghoul(ctx, w / 2, h * 0.52, 150, "rgba(20,3,4,.65)", "rgba(255,170,60,.35)")
    _write(ctx, "DRIVE-IN MOVIE", w / 2, h * 0.36, 150, "#ffd98a")
    _write(ctx, "OF THE DEAD", w / 2, h * 0.63, 150, "#ffd98a")
    _write(ctx, "ALL NIGHT · EVERY NIGHT", w / 2, h * 0.87, 52, "#e9a56a")


def _intermission(ctx, w, h):
    _sky(ctx, w, h, "#0f5b62", "#0b3038")
    _write(ctx, "INTERMISSION", w / 2, h * 0.2, 120, "#ffe9b0")
    _write(ctx, "THE SNACK BAR IS HUNGRY", w / 2, h * 0.89, 60, "#ffb84d")
    for x, color in ((w * 0.3, "#c8231f"), (w * 0.5, "#e8d9b0"), (w * 0.7, "#c8231f")):  # Cups with teeth
        ctx.fillStyle = color
        ctx.beginPath()
        for px, py in ((-62, 170), (62, 170), (46, 360), (-46, 360)):
            ctx.lineTo(x + px, py)
        ctx.fill()
        ctx.fillStyle = "#101316"
        ctx.fillRect(x - 5, 120, 10, 55)
        ctx.beginPath()
        ctx.ellipse(x - 22, 220, 10, 14, 0, 0, 2 * pi)
        ctx.ellipse(x + 22, 220, 10, 14, 0, 0, 2 * pi)
        ctx.fill()
        ctx.fillRect(x - 34, 262, 68, 36)
        ctx.fillStyle = "#ffffff"
        for i in range(6):
            ctx.fillRect(x - 32 + i * 11, 262, 8, 12)
            ctx.fillRect(x - 32 + i * 11, 286, 8, 12)


def _boss_card(name, line):
    def paint(ctx, w, h):
        _sky(ctx, w, h, "#050507", "#5d0a0c")
        _ghoul(ctx, w / 2, h * 0.42, 145, "#000000", "#ff5a2a")
        _write(ctx, name, w / 2, h * 0.7, 150, "#ffe2b0")
        _write(ctx, line, w / 2, h * 0.89, 56, "#ff9a5a")
    return paint


def _film(paint, seed=1):
    def whole(ctx, w, h):
        ctx.textAlign, ctx.textBaseline = "center", "middle"
        paint(ctx, w, h)
        _old_film(ctx, w, h, seed)
    material = painted(1024, 512, whole)
    material.fog = False
    return material


# ---- vehicles, all pointing to -z ---------------------------------------

def _wheel(b, x, z, radius=0.35, width=0.2):
    side = 1 if x > 0 else -1

    def disc(family, color, r, reach):
        b.limb(family, color, (x - side * width / 2, radius, z), (x + side * (width / 2 + reach), radius, z), r, r, 16, joints=False)

    disc("matte", TYRE, radius, 0)
    disc("matte", CREAM, radius * 0.74, 0.008)
    disc("matte", TYRE, radius * 0.56, 0.014)
    disc("hard", CHROME, radius * 0.44, 0.03)


def _car(b):
    """A finned saloon with too many teeth."""
    b.profile("paint", "#ffffff", [(-2.42, 0.34), (2.36, 0.34), (2.42, 0.7), (2.2, 0.88), (0.9, 0.95),
                                   (-1.4, 0.93), (-2.46, 0.93), (-2.46, 0.6)], 1.82, bevel=0.07)
    for side in (-1, 1):  # Fins, and a flash of chrome along the doors
        b.profile("paint", "#ffffff", [(-0.9, 0.88), (-1.6, 0.9), (-2.46, 0.86), (-2.56, 1.16), (-2.3, 1.13)],
                  0.13, (side * 0.8, 0, 0), bevel=0.03)
        b.limb("hard", CHROME, (side * 0.915, 0.7, -2), (side * 0.915, 0.6, 2.2), 0.022, 0.022, 6)
        b.ball("glow", "#ff2a1a", (0.07, 0.1, 0.05), (side * 0.8, 0.93, 2.5), detail=10)
        b.ball("hard", CHROME, (0.17, 0.17, 0.08), (side * 0.66, 0.7, -2.4), detail=14)
        b.ball("glow", "#ffe7ae", (0.125, 0.125, 0.07), (side * 0.66, 0.7, -2.44), detail=14)
        for z in (-1.5, 1.45):
            _wheel(b, side * 0.84, z)
            b.ball("matte", DARK, (0.06, 0.43, 0.46), (side * 0.89, 0.4, z), detail=14)
    b.profile("hard", "#141b20", [(0.72, 0.9), (0.3, 1.37), (-1, 1.37), (-1.62, 0.9)], 1.46, bevel=0.03)
    b.profile("paint", "#ffffff", [(0.4, 1.35), (0.25, 1.44), (-0.95, 1.44), (-1.12, 1.35)], 1.54, bevel=0.03)
    for side in (-1, 1):
        for a, c in (((0.9, -0.74), (1.38, -0.3)), ((0.9, 0.2), (1.38, 0.2)), ((0.9, 1.6), (1.38, 1.02))):
            b.limb("paint", "#ffffff", (side * 0.74, a[0], a[1]), (side * 0.74, c[0], c[1]), 0.035, 0.03, 6, joints=False)
    b.rounded("hard", DARK, (1.05, 0.2, 0.06), (0, 0.6, -2.42), bevel=0.02)
    for i in range(9):
        b.ball("hard", CHROME, (0.042, 0.1, 0.04), (-0.44 + i * 0.11, 0.6, -2.46), detail=8)
    for z, y in ((-2.5, 0.42), (2.5, 0.46)):
        b.limb("hard", CHROME, (-0.86, y, z), (0.86, y, z), 0.075, 0.075, 10)
        for x in (-0.42, 0.42):
            b.ball("hard", CHROME, (0.06, 0.13, 0.08), (x, y + 0.02, z * 1.01), detail=10)
    b.limb("hard", CHROME, (0, 0.96, -2.1), (0, 0.97, -1.2), 0.02, 0.012, 6)


def _rod(b):
    """An open hot rod with its engine on show."""
    b.profile("paint", "#ffffff", [(0.55, 0.42), (0.55, 0.95), (-0.5, 0.9), (-1.9, 0.88), (-2.35, 0.62), (-2.3, 0.4)], 1.3, bevel=0.07)
    b.rounded("matte", "#3b1d14", (1.06, 0.1, 1.25), (0, 0.93, 0.35), bevel=0.03)
    b.rounded("matte", "#5a2a1c", (1.1, 0.5, 0.24), (0, 1.05, 1.05), (0.2, 0, 0), 0.06)
    b.rounded("paint", "#ffffff", (0.72, 0.72, 0.22), (0, 0.78, -2.1), bevel=0.05)
    b.rounded("hard", DARK, (0.56, 0.58, 0.05), (0, 0.78, -2.21), bevel=0.02)
    for i in range(7):
        b.limb("hard", CHROME, (-0.24 + i * 0.08, 0.52, -2.24), (-0.24 + i * 0.08, 1.04, -2.24), 0.012, 0.012, 5)
    for side in (-1, 1):
        b.limb("matte", DARK, (side * 0.36, 0.42, -2.3), (side * 0.42, 0.42, 1.9), 0.06, 0.06, 6)
        _wheel(b, side * 0.78, -1.85, 0.33, 0.2)
        _wheel(b, side * 0.76, 1.5, 0.44, 0.32)
        b.profile("paint", "#ffffff", [(-0.85, 0.5), (-1, 0.92), (-1.4, 1.04), (-1.9, 0.95), (-2.2, 0.6), (-2, 0.6), (-1.5, 0.95), (-1.05, 0.8)],
                  0.36, (side * 0.76, 0, 0), bevel=0.02)
        b.ball("hard", CHROME, (0.14, 0.14, 0.13), (side * 0.52, 0.86, -2.2), detail=12)
        b.ball("glow", "#ffe7ae", (0.11, 0.11, 0.05), (side * 0.52, 0.86, -2.31), detail=12)
        b.ball("glow", "#ff2a1a", (0.06, 0.06, 0.04), (side * 0.45, 0.72, 2.36), detail=9)
        for i in range(4):  # Exhausts
            z = -1.55 + i * 0.24
            b.limb("hard", CHROME, (side * 0.2, 0.86, z), (side * 0.44, 0.7, z + 0.06), 0.035, 0.035, 7)
        b.limb("hard", CHROME, (side * 0.45, 0.68, -1.5), (side * 0.7, 0.5, 0.6), 0.055, 0.06, 8)
        b.limb("hard", CHROME, (side * 0.58, 0.95, -0.42), (side * 0.56, 1.36, -0.22), 0.02, 0.02, 6)
    b.rounded("hard", "#4b5157", (0.42, 0.42, 1), (0, 0.72, -1.25), bevel=0.05)
    for i in range(3):
        b.limb("hard", CHROME, (0, 0.95, -1.55 + i * 0.3), (0, 1.12, -1.55 + i * 0.3), 0.08, 0.1, 10)
    b.limb("hard", CHROME, (-0.56, 1.36, -0.22), (0.56, 1.36, -0.22), 0.02, 0.02, 6)
    b.limb("matte", DARK, (-0.3, 1.02, -0.12), (-0.3, 1.1, 0.02), 0.17, 0.17, 14, joints=False)


def _truck(b):
    """A food van, with its hatch on the +x side."""
    b.rounded("paint", "#ffffff", (2.3, 1.15, 5.9), (0, 1, 0.2), bevel=0.12)
    b.rounded("matte", CREAM, (2.3, 1.5, 4.9), (0, 2.3, 0.7), bevel=0.14)
    b.profile("hard", "#141b20", [(2.72, 1.5), (2.3, 2.5), (1.6, 2.6), (1.6, 1.5)], 2.1, bevel=0.05)
    b.profile("matte", CREAM, [(2.42, 2.42), (2.2, 2.72), (1.6, 2.95), (1.6, 2.42)], 2.2, bevel=0.06)
    b.limb("hard", CHROME, (-1.05, 0.5, -2.95), (1.05, 0.5, -2.95), 0.1, 0.1, 9)
    b.limb("hard", CHROME, (-1.05, 0.5, 3.18), (1.05, 0.5, 3.18), 0.08, 0.08, 9)
    b.rounded("hard", DARK, (1.1, 0.34, 0.08), (0, 0.95, -2.75), bevel=0.03)
    for side in (-1, 1):
        b.ball("glow", "#ffe7ae", (0.15, 0.15, 0.07), (side * 0.8, 1, -2.76), detail=12)
        for z in (-1.8, 2):
            _wheel(b, side * 1.04, z, 0.42, 0.24)
        b.box("hard", CHROME, (0.03, 0.06, 5.5), (side * 1.16, 1.52, 0.2))
        b.box("glow", "#f5b54a", (0.03, 0.85, 2.2), (side * 1.15, 2.2, 0.8))
        b.box("matte", DARK, (0.05, 0.9, 0.07), (side * 1.16, 2.2, 0.8))
        b.rounded("hard", CHROME, (0.22, 0.05, 2.5), (side * 1.2, 1.76, 0.8), bevel=0.015)
        for i in range(8):  # Striped awning
            b.box("cloth", "#b3201c" if i % 2 else "#e8dfc4", (0.5, 0.03, 0.325), (side * 1.25, 2.78, -0.34 + i * 0.325), (0, 0, -side * 0.45))
        for i, x in enumerate((0.55, 1.1)):  # A customer who never left
            b.ball("matte", DARK, (0.02, 0.17, 0.14), (side * 1.16, 2.25, x), detail=9)
            b.ball("matte", DARK, (0.02, 0.2, 0.26), (side * 1.16, 1.92, x), detail=9)
    b.limb("hard", STEEL, (0, 3, 1.6), (0, 3.1, 1.6), 0.25, 0.25, 12, joints=False)


def _wrecks(b):
    """Three crushed cars in a pile."""
    rng = random.Random(4)
    for i, color in enumerate((RUST, "#4c5a57", "#7a2a1c")):
        y = 0.12 + i * 0.94
        b.profile("matte", color, [(-2.35, 0.1), (2.3, 0.05), (2.4, 0.5), (1, 0.62), (0.6, 0.86), (-0.7, 0.8), (-1.2, 0.6), (-2.4, 0.56)],
                  1.95, (rng.uniform(-0.06, 0.06), y, rng.uniform(-0.1, 0.1)), (rng.uniform(-0.03, 0.03), rng.uniform(-0.07, 0.07), 0), 0.08)
        b.box("matte", DARK, (1.98, 0.17, 1.2), (0, y + 0.65, 0.1))
        for z in (-1.5, 1.5):
            for side in (-1, 1):
                b.limb("matte", TYRE, (side * 0.8, y + 0.2, z), (side * 1.03, y + 0.2, z), 0.31, 0.31, 12, joints=False)
        b.limb("hard", STEEL, (-0.9, y + 0.3, -2.42), (0.7, y + 0.18, -2.46), 0.06, 0.06, 7)


def _tyres(b):
    for i in range(4):
        ring = three.TorusGeometry.new(0.42, 0.145, 5, 12)
        b.add("matte", TYRE if i % 2 else "#202124", ring, (0.05 * sin(i * 2), 0.145 + i * 0.27, 0.05 * cos(i * 3)), (pi / 2, 0, 0))


# ---- buildings ----------------------------------------------------------

def _neon(b, color, points, r=0.035):
    for p, q in zip(points, points[1:]):
        b.limb("glow", color, p, q, r, r, 6, joints=False)


def _square(x0, z0, x1, z1, y):
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), (x0, y, z0)]


def _projection(b, tubes, x, z, w, d, h):
    """The booth that the movie comes from. Its window faces the screen."""
    b.box("matte", "#4d5a5a", (w, h - 0.25, d), (x, (h - 0.25) / 2, z))
    b.box("matte", "#7c1f1b", (w + 0.03, 0.8, d + 0.03), (x, 0.4, z))
    b.rounded("matte", CREAM, (w + 0.4, 0.28, d + 0.4), (x, h - 0.14, z), bevel=0.05)
    for i in (-1, 1):
        b.box("matte", DARK, (1, 0.5, 0.06), (x + i * 0.9, 2.3, z - d / 2))
        b.box("glow", "#fff3cf", (0.7, 0.28, 0.08), (x + i * 0.9, 2.3, z - d / 2))
    b.box("matte", "#22302f", (1, 2.1, 0.08), (x - 1.2, 1.05, z + d / 2))
    b.ball("hard", CHROME, (0.05, 0.05, 0.05), (x - 0.85, 1.05, z + d / 2 + 0.07), detail=8)
    _neon(tubes, TEAL, _square(x - w / 2 - 0.22, z - d / 2 - 0.22, x + w / 2 + 0.22, z + d / 2 + 0.22, h - 0.14))


def _tickets(b, tubes, x, z, w, d, h):
    b.box("matte", "#7c1f1b", (w, 1.1, d), (x, 0.55, z))
    b.box("glow", "#f5b54a", (w - 0.2, 1.1, d - 0.2), (x, 1.65, z))
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box("matte", CREAM, (0.2, h - 0.3, 0.2), (x + sx * (w / 2 - 0.1), h / 2, z + sz * (d / 2 - 0.1)))
    b.ball("matte", DARK, (0.32, 0.36, 1.21), (x + 0.2, 1.35, z), detail=12)
    b.ball("matte", DARK, (0.17, 0.21, 1.22), (x + 0.2, 1.8, z), detail=12)
    b.rounded("matte", "#7c1f1b", (w + 0.5, 0.75, d + 0.5), (x, h - 0.45, z), bevel=0.06)
    for y in (h - 0.82, h - 0.08):
        _neon(tubes, AMBER, _square(x - w / 2 - 0.27, z - d / 2 - 0.27, x + w / 2 + 0.27, z + d / 2 + 0.27, y))


def _diner(b, tubes, x, z, w, d, h):
    left, right, top, bottom = x - w / 2, x + w / 2, z - d / 2, z + d / 2
    b.box("matte", "#7a1f1a", (w, 1.05, d), (x, 0.525, z))
    b.box("hard", CHROME, (w + 0.05, 0.07, d + 0.05), (x, 1.07, z))
    b.box("glow", "#f0a93c", (w - 0.1, 1.55, d - 0.1), (x, 1.85, z))
    b.box("matte", CREAM, (w, 1.1, d), (x, 3.15, z))
    for i in range(9):  # Window frames
        b.box("matte", "#4a1713", (0.08, 1.6, 0.13), (left, 1.85, top + i * d / 8))
        b.box("matte", "#4a1713", (0.08, 1.6, 0.13), (right, 1.85, top + i * d / 8))
    for i in range(6):
        b.box("matte", "#4a1713", (0.13, 1.6, 0.08), (left + i * w / 5, 1.85, top))
        b.box("matte", "#4a1713", (0.13, 1.6, 0.08), (left + i * w / 5, 1.85, bottom))
    b.box("matte", "#3a1512", (0.1, 2.25, 1.2), (left - 0.02, 1.13, z + 0.7))  # Door
    b.box("glow", "#ffcf6a", (0.12, 1.2, 0.8), (left - 0.03, 1.5, z + 0.7))
    rng = random.Random(8)
    for i, spot in enumerate((-4.6, -3.2, -1.9, 2.5, 3.9, 4.8)):  # Regulars at the counter
        tall = rng.uniform(-0.12, 0.12)
        b.ball("matte", "#33220f", (0.03, 0.2, 0.17), (left + 0.03, 1.92 + tall, z + spot), detail=10)
        b.ball("matte", "#33220f", (0.03, 0.4, 0.33), (left + 0.03, 1.4 + tall, z + spot), detail=10)
    # The canopy, held up by leaning red posts
    west = left - 3.6
    middle, wide = (west + right + 0.6) / 2, right + 0.6 - west
    b.box("matte", "#cfc3a4", (wide, 0.16, d + 1.9), (middle, h + 0.12, z))
    b.rounded("matte", "#8f1a18", (wide + 0.2, 0.36, d + 2.1), (middle, h + 0.36, z), bevel=0.08)
    b.box("matte", "#8f8a78", (2.6, 1.7, d * 0.5), (x + 0.6, h + 1.3, z - 0.8))
    for y in (h + 0.26, h + 0.46):
        _neon(tubes, NEON, _square(west - 0.13, top - 1.08, right + 0.73, bottom + 1.08, y))
    for i in range(12):
        b.ball("glow", "#ffe2a0", (0.07, 0.05, 0.07), (west + 0.5, h + 0.03, top - 0.6 + i * (d + 1.2) / 11), detail=8)


def _jukebox(b, tubes, x, z, w, d, _h):
    """Against the diner wall, facing the lot (-x)."""
    front = x - w / 2
    b.box("matte", "#4a1d12", (w - 0.06, 1.15, d), (x, 0.575, z))
    b.limb("matte", "#4a1d12", (x - w / 2 + 0.03, 1.15, z), (x + w / 2 - 0.03, 1.15, z), d / 2, d / 2, 26, joints=False)
    b.box("glow", "#ffb34a", (0.04, 0.42, 0.72), (front, 1.2, z))  # Window onto the records
    for i in range(7):
        b.limb("matte", DARK, (front - 0.03, 1.12, z - 0.27 + i * 0.09), (front - 0.03, 1.32, z - 0.27 + i * 0.09), 0.022, 0.022, 6, joints=False)
    b.box("hard", CHROME, (0.05, 0.05, d), (front, 0.93, z))
    for i in range(10):  # Buttons
        b.box("glow", "#fff0d0" if i % 3 else "#ff4a4a", (0.04, 0.05, 0.05), (front - 0.02, 0.85, z - 0.36 + i * 0.08))
    b.box("matte", "#1d1512", (0.04, 0.55, 0.7), (front, 0.45, z))
    for i in range(6):
        b.box("hard", CHROME, (0.05, 0.5, 0.02), (front - 0.01, 0.45, z - 0.3 + i * 0.12))
    for r, color in ((d / 2 - 0.05, NEON), (d / 2 - 0.12, "#ffd24a"), (d / 2 - 0.19, "#54ff6a")):
        arch = [(front - 0.03, 1.15 + r * sin(a), z + r * cos(a)) for a in (i * pi / 12 for i in range(13))]
        _neon(tubes, color, [(front - 0.03, 0.12, z + r), *arch, (front - 0.03, 0.12, z - r)], 0.022)


def _post(b, _tubes, x, z, w, _d, h):
    b.limb("matte", "#8f1a18", (x + 0.1, 0, z), (x - 0.12, h + 0.1, z), w * 0.42, w * 0.5, 8, joints=False)


def _pylon(b, tubes, x, z, w, d, h):
    b.box("matte", "#5f1616", (w, h + 0.4, d), (x, h / 2 + 0.2, z))  # Up to the sign
    for i in range(9):
        b.box("hard", CHROME, (w + 0.02, 0.05, d + 0.02), (x, 0.4 + i * 0.4, z))


def _hoarding(b, _tubes, x, z, w, d, h):
    for i in range(5):
        b.box("matte", "#3a2a1d", (0.5, h, 0.16), (x, h / 2, z - d / 2 + 0.08 + i * (d - 0.16) / 4))
    for i in range(7):
        b.box("matte", "#57432e" if i % 2 else "#4b3926", (w, h / 7 - 0.03, d), (x, (i + 0.5) * h / 7, z))


def _paint_pylon(ctx, w, h):
    ctx.fillStyle = "#5f1216"
    ctx.fillRect(0, 0, w, h)
    ctx.textAlign, ctx.textBaseline = "center", "middle"
    ctx.shadowColor, ctx.shadowBlur = "#ff3a3a", 22
    _write(ctx, "OF THE DEAD", w / 2, h * 0.37, 92, "#ff8a7a", w * 0.86)
    ctx.shadowColor = "#ffb03a"
    _write(ctx, "DRIVE-IN", w / 2, h * 0.17, 150, "#ffe2a0", w * 0.86)
    ctx.shadowBlur = 0
    ctx.fillStyle = "#f2d28a"
    ctx.fillRect(w * 0.14, h * 0.5, w * 0.72, h * 0.42)
    for i, text in enumerate(("SHAKES", "FRIES", "BRAINS")):
        _write(ctx, text, w / 2, h * (0.57 + i * 0.14), 66, "#5f1216")


# ---- putting it together ------------------------------------------------

class DriveIn:
    """What the lights need to reach: `glowing` meshes, the neon `tubes`, the film and its beam."""

    def __init__(self, scene, surfaces):
        self.scene = scene
        self.surfaces = surfaces
        self.glowing = []  # (mesh, its usual material)
        self.time = 0
        self.films = [_film(paint, i) for i, paint in enumerate((_feature, _title_card, _intermission))]
        self.boss_films = {
            "usher": _film(_boss_card("THE USHER", "PLEASE STAY SEATED")),
            "projectionist": _film(_boss_card("THE PROJECTIONIST", "FINAL REEL · NO REFUNDS")),
        }
        self._place_vehicles()
        self._place_buildings()
        self._place_screen()
        self._place_litter()
        self._place_trees()

    def show_film(self, boss):
        """The picture that belongs on the screen now."""
        return self.boss_films.get(boss) or self.films[int(self.time / FILM_TIME) % len(self.films)]

    def _add(self, group, parent=None):
        """Put a finished model in the scene, noting which parts lose their glow in a blackout."""
        glow = self.surfaces.materials["glow"]
        for i in range(group.children.length):
            part = group.children[i]
            if part.material.uuid == glow.uuid:
                self.glowing.append((part, glow))
        (parent or self.scene).add(group)

    def _crowd(self, draw, spots, colors=None, detail=0.5, shadow=True):
        """Many copies of one model for the price of one. Spots are (x, y, z, turn, scale)."""
        b = Builder(detail)
        draw(b)
        model = b.build(self.surfaces)
        paint, matte = (self.surfaces.materials[name].uuid for name in ("paint", "matte"))
        group = three.Group.new()
        place = three.Object3D.new()
        for i in range(model.children.length):
            part = model.children[i]
            copies = three.InstancedMesh.new(part.geometry, part.material, len(spots))
            for j, (x, y, z, turn, scale) in enumerate(spots):
                place.position.set(x, y, z)
                place.rotation.set(0, turn, 0)
                place.scale.setScalar(scale)
                place.updateMatrix()
                copies.setMatrixAt(j, place.matrix)
                if colors and part.material.uuid == paint:
                    copies.setColorAt(j, three.Color.new(colors[j]))
            copies.castShadow = shadow and part.material.uuid in (paint, matte)
            copies.receiveShadow = shadow
            group.add(copies)
        self._add(group)

    def _place_vehicles(self):
        for kind, draw in (("car", _car), ("rod", _rod), ("truck", _truck), ("wrecks", _wrecks), ("tyres", _tyres)):
            props = [p for p in arena.PROPS if p[0] == kind]
            # Sideways ones point to -x
            spots = [(x, 0, z, pi / 2 if w > d else 0, 1) for _kind, x, z, w, d, _h in props]
            first = {"car": 0, "rod": 7, "truck": 1}.get(kind, 0)
            colors = [PAINTS[(first + i * 3) % len(PAINTS)] for i in range(len(props))]
            self._crowd(draw, spots, colors)

    def _place_buildings(self):
        b, tubes = Builder(0.6), Builder(0.6)
        draw = {"projection": _projection, "diner": _diner, "jukebox": _jukebox, "tickets": _tickets, "post": _post,
                "pylon": _pylon, "hoarding": _hoarding}
        for kind, *shape in arena.PROPS:
            if kind in draw:
                draw[kind](b, tubes, *shape)
        for x in (-10, -5, 5, 10):  # Legs of the screen
            b.limb("matte", "#1b1f22", (x, 0, -31.5), (x, 17, -30.9), 0.28, 0.22, 7, joints=False)
        b.box("matte", "#1b1f22", (25.4, 13.2, 0.5), (0, SCREEN[1], SCREEN[2] - 0.4))
        self._add(b.build(self.surfaces, shadow=True))
        self.tubes = tubes.build(self.surfaces)
        self.scene.add(self.tubes)

        # The sign is turned towards the place where the player starts
        _kind, x, z, *_ = next(p for p in arena.PROPS if p[0] == "pylon")
        turn = atan2(arena.PLAYER_START[0] - x, arena.PLAYER_START[1] - z)
        sign = three.Group.new()
        sign.position.set(x, 9, z)
        sign.rotation.y = turn
        frame = Builder(0.6)
        frame.rounded("matte", "#3d0d10", (5, 5.2, 0.4), (0, 0, 0), bevel=0.08)
        for i in range(11):  # Bulbs running round the edge
            for spot in ((-2.42, -2.4 + i * 0.48), (2.42, -2.4 + i * 0.48), (-2.4 + i * 0.48, 2.52), (-2.4 + i * 0.48, -2.52)):
                frame.ball("glow", "#ffdf9a", (0.07, 0.07, 0.05), (*spot, 0.22), detail=8)
        for i in range(3):  # An arrow to the diner
            frame.box("glow", AMBER, (0.9 - i * 0.28, 0.16, 0.1), (0, -2.85 - i * 0.18, 0.1))
        self._add(frame.build(self.surfaces), sign)
        face = painted(640, 670, _paint_pylon)
        board = mesh(three.PlaneGeometry.new(4.6, 4.8), face, (0, 0, 0.215))
        sign.add(board)
        self.scene.add(sign)
        self.glowing.append((board, face))

        plane = three.PlaneGeometry.new(1.5, 2.2)
        _kind, x, z, w, *_ = next(p for p in arena.PROPS if p[0] == "hoarding")
        for i, side in enumerate((-1, 1)):
            for j in range(4):
                poster = paint_poster((i * 4 + j) * 47 % 360)
                board = mesh(plane, painted(150, 220, poster, lit=True), (x + side * (w / 2 + 0.02), 1.65, z - 2.9 + j * 1.93))
                board.rotation.y = side * pi / 2
                self.scene.add(board)

    def _place_screen(self):
        self.screen = mesh(three.PlaneGeometry.new(24.4, 12.2), self.films[0], SCREEN)
        self.scene.add(self.screen)
        # Light from the booth, spreading towards the screen
        length = 23.6
        cone = three.CylinderGeometry.new(0.12, 8.2, length, 4, 1, True)
        cone.rotateY(pi / 4)
        cone.scale(1.9, 1, 0.95)
        cone.translate(0, -length / 2, 0)
        cone.rotateX(-pi / 2)
        self.beam = mesh(cone, three.MeshBasicMaterial.new(js(
            color="#bcd6e6", transparent=True, opacity=0.026, depthWrite=False, fog=False,
            blending=three.AdditiveBlending, side=three.DoubleSide)), (0, 2.5, -7.7))
        self.beam.lookAt(*SCREEN)
        self.scene.add(self.beam)

    def _place_litter(self):
        rng = random.Random(21)
        # Speakers on poles, one beside each car that faces the screen
        poles = [(x + 1.35, 0, z - 0.3, 0, 1) for kind, x, z, w, d, _h in arena.PROPS if kind in ("car", "rod") and d > w]

        def pole(b):
            b.limb("matte", "#3b4144", (0, 0, 0), (0, 1.25, 0), 0.03, 0.025, 6, joints=False)
            b.rounded("hard", "#8b9197", (0.17, 0.22, 0.11), (0, 1.3, 0), bevel=0.03)
            b.limb("matte", "#7a2a1c", (0, 0, 0), (0, 0.14, 0), 0.1, 0.09, 8, joints=False)
        self._crowd(pole, poles, shadow=False)

        # Rubble swept up against the fence
        def rubble(b):
            for i in range(5):
                a, r = i * 1.3, 0.75 * (i / 5) ** 0.5
                size = 0.32 - i * 0.03
                b.add("matte", ("#3b3029", "#4a3c32", RUST)[i % 3], three.DodecahedronGeometry.new(1, 0),
                      (cos(a) * r, size * 0.35, sin(a) * r), (i, i * 2, 0), (size * 1.3, size * 0.7, size))
            b.box("matte", "#5a4530", (0.1, 0.05, 1.3), (0.1, 0.3, 0), (0.35, 0.8, 0.1))
            b.box("matte", "#46403a", (0.09, 0.05, 1), (-0.3, 0.22, 0.2), (-0.3, -0.5, 0.2))
        heaps = []
        for _ in range(30):
            along, edge = rng.uniform(-24.5, 24.5), rng.choice((-24.9, 24.9))
            x, z = (along, edge) if rng.random() < 0.5 else (edge, along)
            heaps.append((x, 0, z, rng.uniform(0, 6), rng.uniform(0.7, 1.35)))
        self._crowd(rubble, heaps, shadow=False)

        # Strings of flags from the sign and the booth to the fence
        b = Builder(0.6)
        for a, c in (((14.6, 11.4, -6.8), (0, 3.1, -6)), ((0, 3.1, -6), (-25.4, 5, -9)), ((14.6, 11.4, -6.8), (25.4, 5, -20)),
                     ((5, 3.1, 16.5), (-25.4, 5, 14)), ((5, 3.1, 16.5), (8, 3.9, 6))):
            steps = max(4, round(((c[0] - a[0]) ** 2 + (c[2] - a[2]) ** 2) ** 0.5 / 0.8))
            last = a
            turn = atan2(-(c[2] - a[2]), c[0] - a[0])
            for i in range(1, steps + 1):
                t = i / steps
                spot = tuple(p + (q - p) * t for p, q in zip(a, c))
                spot = (spot[0], spot[1] - 0.9 * sin(pi * t) * (1 if steps > 12 else 0.4), spot[2])
                b.limb("matte", "#24201d", last, spot, 0.012, 0.012, 5, joints=False)
                flag = three.CircleGeometry.new(0.26, 3, -pi / 2)
                for side in (0, pi):
                    copy = flag.clone()
                    b.add("cloth", ("#b3201c", "#d8922c", "#1f7f86")[i % 3], copy, (spot[0], spot[1] - 0.17, spot[2]), (0, turn + side, 0))
                last = spot
        self.scene.add(b.build(self.surfaces))

    def _place_trees(self):
        rng = random.Random(12)

        def pine(b):
            b.limb("matte", "#17110e", (0, 0, 0), (0, 5, 0), 0.3, 0.2, 6, joints=False)
            for i in range(4):
                b.limb("matte", "#0b1512" if i % 2 else "#0e1a16", (0, 2.2 + i * 2.6, 0), (0, 6.2 + i * 2.9, 0),
                       2.7 - i * 0.55, 0.05, 9, joints=False)
        spots = []
        while len(spots) < 50:
            a, r = rng.uniform(0, 2 * pi), rng.uniform(33, 62)
            x, z = cos(a) * r * 1.1, sin(a) * r
            if max(abs(x), abs(z)) < 30 or (abs(x) < 15 and z < -20 and z > -48):  # Keep the screen clear
                continue
            spots.append((x, -0.2, z, rng.uniform(0, 6), rng.uniform(0.75, 1.5)))
        self._crowd(pine, spots, shadow=False)
