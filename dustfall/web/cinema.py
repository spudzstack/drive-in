"""The old neon cinema, seen on the title screen and behind the arena."""

from math import pi, sin

from .builder import Builder
from .interop import document, js, mesh, three

TEAL, AMBER = "#35ffe0", "#ffc53a"


def _sign(width, height, paint):
    canvas = document.createElement("canvas")
    canvas.width, canvas.height = width, height
    paint(canvas.getContext("2d"), width, height)
    texture = three.CanvasTexture.new(canvas)
    texture.colorSpace = three.SRGBColorSpace
    texture.anisotropy = 8
    return three.MeshBasicMaterial.new(js(map=texture))


def _paint_marquee(ctx, w, h, lines=("TONIGHT ONLY", "DRIVE-IN MOVIE", "OF THE DEAD")):
    glow = ctx.createRadialGradient(w / 2, h / 2, 20, w / 2, h / 2, w * 0.6)
    glow.addColorStop(0, "#fff0cf")
    glow.addColorStop(1, "#c08a62")
    ctx.fillStyle = glow
    ctx.fillRect(0, 0, w, h)
    ctx.fillStyle = "rgba(70,30,20,.45)"
    for i in range(1, 9):
        ctx.fillRect(0, i * h / 9, w, 3)
    ctx.textAlign, ctx.textBaseline = "center", "middle"
    for text, (y, size, color) in zip(lines, ((0.17, 58, "#7a1410"), (0.5, 128, "#a81410"), (0.84, 66, "#7a1410"))):
        ctx.font = f"900 {size}px 'Arial Narrow', 'Liberation Sans Narrow', Impact, sans-serif"
        ctx.fillStyle = color
        ctx.fillText(text, w / 2, h * y, w * 0.92)


def marquee(*lines):
    """A sign for the front of the cinema with three lines of text."""
    return _sign(1024, 260, lambda ctx, w, h: _paint_marquee(ctx, w, h, lines))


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


def build(surfaces):
    """The whole front of the cinema, facing +z and standing on the ground."""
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
    sign = mesh(plane.new(6.9, 1.6), board, (0, 3.96, 1.12))
    sign.name = "marquee"
    root.add(sign)
    root.add(mesh(plane.new(1.2, 6), _sign(200, 1000, _paint_tower), (-1.9, 7.95, 0.07)))
    for i, x in enumerate((-4.85, -3.95, 3.95, 4.85)):
        root.add(mesh(plane.new(0.7, 1.05), _sign(140, 210, _paint_poster(i * 80 + 5)), (x, 1.6, -0.08)))
    return root
