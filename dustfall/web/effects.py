"""Pooled sparks and bullet tracers."""

import random
from array import array
from math import sqrt

from .interop import document, js, mesh, three, window

MAX_SPARKS = 220
MAX_TRACERS = 20
HIDDEN = -100.0


def _soft_dot():
    canvas = document.createElement("canvas")
    canvas.width = canvas.height = 32
    ctx = canvas.getContext("2d")
    fade = ctx.createRadialGradient(16, 16, 0, 16, 16, 16)
    fade.addColorStop(0, "rgba(255,255,255,1)")
    fade.addColorStop(0.4, "rgba(255,255,255,.8)")
    fade.addColorStop(1, "rgba(255,255,255,0)")
    ctx.fillStyle = fade
    ctx.fillRect(0, 0, 32, 32)
    return three.CanvasTexture.new(canvas)


class Effects:
    def __init__(self, scene):
        self.sparks = []
        self.dirty = False
        # Positions are built in one Python array and copied across in a single call.
        self.positions = array("f", [HIDDEN] * (MAX_SPARKS * 3))
        self.colors = array("f", [1.0] * (MAX_SPARKS * 3))
        geometry = three.BufferGeometry.new()
        self.position_attr = three.BufferAttribute.new(window.Float32Array.new(MAX_SPARKS * 3), 3)
        self.color_attr = three.BufferAttribute.new(window.Float32Array.new(MAX_SPARKS * 3), 3)
        self.position_attr.array.assign(self.positions)
        geometry.setAttribute("position", self.position_attr)
        geometry.setAttribute("color", self.color_attr)
        points = three.Points.new(
            geometry, three.PointsMaterial.new(js(
                size=0.12, vertexColors=True, map=_soft_dot(), transparent=True, depthWrite=False)),
        )
        points.frustumCulled = False
        scene.add(points)

        self.tracers = []
        box = three.BoxGeometry.new(0.018, 0.018, 1)
        for _ in range(MAX_TRACERS):
            material = three.MeshBasicMaterial.new(
                js(color="#ffe0a0", transparent=True, opacity=0.8, depthWrite=False))
            tracer = mesh(box, material)
            tracer.visible = False
            scene.add(tracer)
            self.tracers.append([tracer, 0])
        self.next_tracer = 0

    def burst(self, pos, color, count, speed=4):
        for _ in range(count):
            dx, dy, dz = (random.gauss(0, 1) for _ in range(3))
            k = speed * random.uniform(0.3, 1.3) / (sqrt(dx * dx + dy * dy + dz * dz) or 1)
            life = random.uniform(0.25, 0.7)
            self.sparks.append([*pos, dx * k, dy * k + speed * 0.3, dz * k, life, color])
        del self.sparks[:-MAX_SPARKS]

    def tracer(self, start, end):
        length = sqrt(sum((b - a) ** 2 for a, b in zip(start, end)))
        if length < 1:
            return
        entry = self.tracers[self.next_tracer]
        self.next_tracer = (self.next_tracer + 1) % MAX_TRACERS
        entry[1] = 0.06
        m = entry[0]
        m.position.set(*((a + b) / 2 for a, b in zip(start, end)))
        m.scale.z = length
        m.lookAt(*end)
        m.visible = True

    def update(self, dt):
        for entry in self.tracers:
            if entry[1] > 0:
                entry[1] -= dt
                if entry[1] <= 0:
                    entry[0].visible = False
        if not self.sparks and not self.dirty:
            return

        self.sparks = [s for s in self.sparks if s[6] > dt]
        self.dirty = bool(self.sparks)  # One extra pass hides the last sparks
        for i in range(1, MAX_SPARKS * 3, 3):
            self.positions[i] = HIDDEN
        for i, s in enumerate(self.sparks):
            s[6] -= dt
            s[4] -= 12 * dt
            s[0] += s[3] * dt
            s[1] = max(0.03, s[1] + s[4] * dt)
            s[2] += s[5] * dt
            j = i * 3
            self.positions[j], self.positions[j + 1], self.positions[j + 2] = s[0], s[1], s[2]
            self.colors[j], self.colors[j + 1], self.colors[j + 2] = s[7]
        self.position_attr.array.assign(self.positions)
        self.color_attr.array.assign(self.colors)
        self.position_attr.needsUpdate = True
        self.color_attr.needsUpdate = True
