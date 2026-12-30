"""Painted signs and posters, and the neon colours."""

from math import pi

from .interop import document, js, three

TEAL, AMBER = "#35ffe0", "#ffc53a"


def painted(width, height, paint, lit=False):
    """A material with a picture on it. It glows, unless it is `lit` by the scene."""
    canvas = document.createElement("canvas")
    canvas.width, canvas.height = width, height
    paint(canvas.getContext("2d"), width, height)
    texture = three.CanvasTexture.new(canvas)
    texture.colorSpace = three.SRGBColorSpace
    texture.anisotropy = 8
    kind = three.MeshStandardMaterial if lit else three.MeshBasicMaterial
    return kind.new(js(map=texture))


def paint_poster(hue):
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
