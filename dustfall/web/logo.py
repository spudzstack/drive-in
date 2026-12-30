"""The dripping slime logo, drawn stroke by stroke so it needs no font file."""

import random
from math import cos, pi, sin

WIDTH, HEIGHT = 1000, 440
TALL = 170  # Letter height before scaling

# Each line of the title and the height of its top edge. Lines are scaled to the same width.
LINES = (("DRIVE-IN MOVIE", 40), ("OF THE DEAD", 196))
LEFT, LINE_WIDTH = 50, 900

# Each letter: advance width, then strokes as points in a box 0-1 wide and 0-1 high
LETTERS = {
    " ": (58, []),
    "-": (88, [[(0, 0.52), (1, 0.48)]]),
    "A": (112, [[(0, 1), (0.5, 0), (1, 1)], [(0.2, 0.68), (0.8, 0.66)]]),
    "D": (108, [[(0, 0), (0, 1), (0.55, 0.95), (1, 0.62), (0.95, 0.3), (0.5, 0.02), (0, 0)]]),
    "E": (94, [[(1, 0), (0, 0.02), (0.02, 1), (1, 0.97)], [(0.02, 0.5), (0.8, 0.48)]]),
    "F": (90, [[(1, 0), (0, 0.02), (0.03, 1)], [(0.02, 0.48), (0.8, 0.46)]]),
    "H": (108, [[(0, 0), (0.03, 1)], [(1, 0), (0.97, 1)], [(0.02, 0.5), (0.98, 0.47)]]),
    "I": (50, [[(0.5, 0), (0.45, 1)]]),
    "M": (134, [[(0, 1), (0.05, 0)], [(0.05, 0), (0.5, 0.7)], [(0.5, 0.7), (0.95, 0)], [(0.95, 0), (1, 1)]]),
    "N": (112, [[(0, 1), (0.02, 0)], [(0.02, 0), (0.98, 1)], [(0.98, 1), (1, 0)]]),
    "O": (114, [[(0.5, 0), (0.1, 0.05), (0, 0.5), (0.1, 0.95), (0.5, 1), (0.9, 0.95), (1, 0.5), (0.9, 0.05), (0.5, 0)]]),
    "R": (106, [[(0.02, 1), (0, 0)], [(0, 0), (0.95, 0), (1, 0.5), (0.02, 0.54)], [(0.4, 0.54), (1, 1)]]),
    "T": (100, [[(0, 0.02), (1, 0)], [(0.5, 0), (0.48, 1)]]),
    "V": (108, [[(0, 0), (0.5, 1)], [(0.5, 1), (1, 0)]]),
}


def _strokes(line):
    """Letter strokes, bouncing up and down a little, and the width of the line."""
    rng = random.Random(5)  # Always the same logo
    x = 0
    placed = []
    for i, letter in enumerate(line):
        advance, strokes = LETTERS[letter]
        w = advance - 44
        rise, tilt = -14 * sin(i / (len(line) - 1) * pi) + rng.uniform(-7, 7), rng.uniform(-0.07, 0.07)
        for stroke in strokes:
            placed.append([
                (x + px * w - (py - 0.5) * tilt * 170, rise + py * TALL)
                for px, py in stroke
            ])
        x += advance + 12
    return placed, x - 56


def _drips(strokes):
    rng = random.Random(11)
    for stroke in strokes:
        low = sorted(stroke, key=lambda p: -p[1])[:2]
        for x, y in low:
            if y > TALL - 60:
                yield x + rng.uniform(-9, 9), y, rng.uniform(28, 105), rng.uniform(5, 9.5)
        for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
            if abs(by - ay) < 25 and rng.random() < 0.75:  # From the horizontals too
                yield (ax + bx) / 2, (ay + by) / 2, rng.uniform(30, 62), rng.uniform(4, 6.5)


def _trace(ctx, points):
    ctx.beginPath()
    ctx.moveTo(*points[0])
    for (ax, ay), (bx, by) in zip(points[1:], points[2:]):
        ctx.quadraticCurveTo(ax, ay, (ax + bx) / 2, (ay + by) / 2)
    ctx.lineTo(*points[-1])


def _splatter(ctx):
    rng = random.Random(3)
    for _ in range(26):
        cx, cy = rng.gauss(500, 210), rng.gauss(125, 50)
        ctx.fillStyle = f"rgba({rng.randint(120, 190)},{rng.randint(14, 42)},8,{rng.uniform(.35, .75):.2f})"
        for _ in range(rng.randint(5, 13)):
            a, d = rng.uniform(0, 2 * pi), rng.expovariate(1 / 26)
            r = max(1.2, 15 - d * 0.17) * rng.uniform(0.3, 1)
            ctx.beginPath()
            ctx.ellipse(cx + cos(a) * d * 1.5, cy + sin(a) * d, r * rng.uniform(1, 1.7), r, a, 0, 2 * pi)
            ctx.fill()


def draw(canvas):
    canvas.width, canvas.height = WIDTH, HEIGHT
    ctx = canvas.getContext("2d")
    _splatter(ctx)
    for line, top in LINES:
        strokes, width = _strokes(line)
        ctx.save()
        ctx.translate(LEFT, top)
        ctx.scale(LINE_WIDTH / width, LINE_WIDTH / width)
        _slime(ctx, strokes)
        ctx.restore()


def _slime(ctx, strokes):
    drips = list(_drips(strokes))
    ctx.lineCap = ctx.lineJoin = "round"

    def layer(style, width, dx=0, dy=0, blur=0):
        ctx.strokeStyle = ctx.fillStyle = style
        ctx.shadowColor, ctx.shadowBlur = "rgba(60,255,20,.55)", blur
        ctx.save()
        ctx.translate(dx, dy)
        for points in strokes:
            ctx.lineWidth = width
            _trace(ctx, points)
            ctx.stroke()
        extra = (width - 38) / 2
        for x, y, length, r in drips:
            ctx.lineWidth = max(1, (r + extra) * 2)
            ctx.beginPath()
            ctx.moveTo(x, y)
            ctx.lineTo(x, y + length)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(x, y + length, max(1, r * 1.35 + extra), 0, 2 * pi)
            ctx.fill()
        ctx.restore()
        ctx.shadowBlur = 0

    slime = ctx.createLinearGradient(0, -30, 0, TALL + 90)
    slime.addColorStop(0, "#a8ff3a")
    slime.addColorStop(0.45, "#3fe813")
    slime.addColorStop(1, "#1c9c08")
    layer("rgba(4,20,2,.95)", 54, blur=26)
    layer("#0f6a04", 42, 2, 4)
    layer(slime, 38)
    # Wet highlight along the upper left of every stroke
    ctx.save()
    ctx.translate(-8, -9)
    ctx.strokeStyle = "rgba(236,255,190,.75)"
    ctx.lineWidth = 5
    for points in strokes:
        _trace(ctx, points)
        ctx.stroke()
    ctx.restore()
    ctx.fillStyle = "rgba(240,255,200,.8)"
    for x, y, length, r in drips:
        ctx.beginPath()
        ctx.ellipse(x - r * 0.35, y + length - r * 0.3, r * 0.3, r * 0.55, 0, 0, 2 * pi)
        ctx.fill()
