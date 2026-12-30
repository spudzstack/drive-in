"""Builds detailed models from many small shapes, merged into very few meshes.

Every part belongs to a surface family (a key of `Surfaces.materials`) and has its
own colour. `Builder.build()` returns one mesh per family, so a gun made of a hundred
parts still costs only two or three draw calls.
"""

import random
from array import array
from math import pi

from .interop import document, js, three



def _canvas_texture(size, paint, repeat, is_color):
    canvas = document.createElement("canvas")
    canvas.width = canvas.height = size
    paint(canvas.getContext("2d"), size)
    texture = three.CanvasTexture.new(canvas)
    texture.wrapS = texture.wrapT = three.RepeatWrapping
    texture.repeat.set(repeat, repeat)
    texture.anisotropy = 4
    if is_color:
        texture.colorSpace = three.SRGBColorSpace
    return texture


def _paint_camo(ctx, s):
    ctx.fillStyle = "#e6e6e6"
    ctx.fillRect(0, 0, s, s)
    for shade in ("#a9a9a9", "#ffffff", "#7d7d7d"):
        ctx.fillStyle = shade
        for _ in range(16):
            x, y = random.random() * s, random.random() * s
            for _ in range(5):
                bx, by = x + random.gauss(0, 18), y + random.gauss(0, 12)
                rx, ry = random.uniform(9, 30), random.uniform(5, 15)
                for ox in (-s, 0, s):  # Wrap around so that the texture tiles
                    ctx.beginPath()
                    ctx.ellipse(bx + ox, by, rx, ry, 0, 0, 2 * pi)
                    ctx.fill()


def _paint_grime(ctx, s):
    ctx.fillStyle = "#d8d4cc"
    ctx.fillRect(0, 0, s, s)
    for _ in range(70):
        x, y, r = random.random() * s, random.random() * s, random.uniform(6, 34)
        ctx.fillStyle = random.choice(("rgba(58,42,28,.16)", "rgba(20,18,16,.14)", "rgba(80,16,10,.16)"))
        for ox in (-s, 0, s):
            ctx.beginPath()
            ctx.ellipse(x + ox, y, r, r * random.uniform(0.4, 1.4), random.random() * 3, 0, 2 * pi)
            ctx.fill()


def _paint_weave(ctx, s):
    ctx.fillStyle = "#808080"
    ctx.fillRect(0, 0, s, s)
    for i in range(0, s, 4):
        ctx.fillStyle = "rgba(255,255,255,.35)"
        ctx.fillRect(i, 0, 2, s)
        ctx.fillStyle = "rgba(0,0,0,.35)"
        ctx.fillRect(0, i, s, 2)


def _paint_wear(ctx, s):
    ctx.fillStyle = "#b4b4b4"
    ctx.fillRect(0, 0, s, s)
    for _ in range(500):
        v = random.randint(90, 250)
        ctx.fillStyle = f"rgba({v},{v},{v},.35)"
        ctx.fillRect(random.random() * s, random.random() * s,
                     random.uniform(1, 14), random.uniform(0.5, 1.5))


class Surfaces:
    """Materials shared by every gun and character."""

    def __init__(self, renderer, reflective=True):
        env = self._reflections(renderer) if reflective else None
        weave = _canvas_texture(64, _paint_weave, 16, False)
        wear = _canvas_texture(256, _paint_wear, 4, False)

        def standard(**options):
            if env:
                options["envMap"] = env
            else:  # Make up for the light that the reflections would have added
                options["metalness"] = options.get("metalness", 0) * 0.45
                del options["envMapIntensity"]
            material = three.MeshStandardMaterial.new(js(vertexColors=True, **options))
            if not env:
                material.color.setScalar(1.25)
            return material

        self.materials = {
            "soft": standard(map=_canvas_texture(512, _paint_camo, 2.4, True), bumpMap=weave,
                             bumpScale=0.6, roughness=0.95, envMapIntensity=0.35),
            "cloth": standard(map=_canvas_texture(256, _paint_grime, 1.3, True), bumpMap=weave,
                              bumpScale=0.8, roughness=1, envMapIntensity=0.25),
            "glove": standard(bumpMap=weave, bumpScale=1.2, roughness=1, envMapIntensity=0.25),
            "matte": standard(roughness=0.85, roughnessMap=wear, metalness=0.05,
                              envMapIntensity=0.6),
            "hard": standard(roughness=0.62, roughnessMap=wear, metalness=0.8,
                             envMapIntensity=1.3),
            "paint": standard(roughness=0.32, metalness=0.35, envMapIntensity=0.9),  # Cars
            "glow": three.MeshBasicMaterial.new(js(vertexColors=True)),
        }

    @staticmethod
    def _reflections(renderer):
        """A tiny night-time street, baked into a reflection map for the metal."""
        room = three.Scene.new()
        room.background = three.Color.new("#1c2830")

        def panel(color, strength, position, size):
            material = three.MeshBasicMaterial.new(js(color=color, side=three.DoubleSide))
            material.color.multiplyScalar(strength)
            m = three.Mesh.new(three.BoxGeometry.new(*size), material)
            m.position.set(*position)
            room.add(m)

        panel("#3a2c24", 0.5, (0, -5, 0), (20, 0.2, 20))
        panel("#ffb070", 5, (-7, 4, -5), (0.2, 4, 5))
        panel("#a8c8e8", 2, (2, 7, 0), (7, 0.2, 4))
        panel("#35ffe0", 1.2, (7, 1, 2), (0.2, 1.5, 8))
        generator = three.PMREMGenerator.new(renderer)
        texture = generator.fromScene(room, 0.03).texture
        generator.dispose()
        return texture


class Builder:
    """Collects parts. Lengths are metres, y is up.

    `detail` below 1 uses fewer polygons, for models that are only seen from a distance.
    """

    def __init__(self, detail=1.0):
        self.detail = detail
        self.bevel_steps = 2 if detail >= 1 else 1
        self.data = {}  # family -> (positions, normals, uvs, colours)

    def add(self, family, color, geometry, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        turn = three.Quaternion.new().setFromEuler(three.Euler.new(*rot))
        self._add(family, color, geometry, at, turn, scale)

    def _add(self, family, color, geometry, at, quaternion, scale=(1, 1, 1)):
        geometry.applyMatrix4(three.Matrix4.new().compose(
            three.Vector3.new(*at), quaternion, three.Vector3.new(*scale)))
        flat = geometry.toNonIndexed() if geometry.index else geometry
        pos = array("f", flat.attributes.position.array.to_py())
        nor = array("f", flat.attributes.normal.array.to_py())
        positions, normals, uvs, colors = self.data.setdefault(
            family, tuple(array("f") for _ in range(4)))
        positions.extend(pos)
        normals.extend(nor)
        # Box-projected texture coordinates, so textures keep one real-world scale.
        for i in range(0, len(pos), 9):
            nx, ny, nz = abs(nor[i]), abs(nor[i + 1]), abs(nor[i + 2])
            u, v = (2, 1) if nx > ny and nx > nz else (0, 2) if ny > nz else (0, 1)
            uvs.extend((pos[i + u], pos[i + v], pos[i + 3 + u], pos[i + 3 + v],
                        pos[i + 6 + u], pos[i + 6 + v]))
        c = three.Color.new(color)
        colors.extend(array("f", (c.r, c.g, c.b)) * (len(pos) // 3))
        geometry.dispose()

    # ---- shapes ---------------------------------------------------------

    def box(self, family, color, size, at, rot=(0, 0, 0)):
        self.add(family, color, three.BoxGeometry.new(*size), at, rot)

    def rounded(self, family, color, size, at, rot=(0, 0, 0), bevel=0.01):
        """A box with softened edges."""
        w, h, d = size
        outline = [(-d / 2, -h / 2), (d / 2, -h / 2), (d / 2, h / 2), (-d / 2, h / 2)]
        self.profile(family, color, outline, w, at, rot, bevel)

    def profile(self, family, color, outline, width, at=(0, 0, 0), rot=(0, 0, 0),
                bevel=0.003, hole=None):
        """A side view cut out of a plate. Points are (forward, up); forward is -z."""
        shape = self._trace(three.Shape.new(), outline)
        if hole:
            shape.holes.push(self._trace(three.Path.new(), hole))
        geometry = three.ExtrudeGeometry.new(shape, js(
            depth=width - 2 * bevel, bevelEnabled=True, bevelThickness=bevel,
            bevelSize=bevel, bevelOffset=-bevel, bevelSegments=self.bevel_steps))
        geometry.translate(0, 0, bevel - width / 2)
        geometry.rotateY(pi / 2)
        self.add(family, color, geometry, at, rot)

    @staticmethod
    def _trace(path, points):
        path.moveTo(*points[0])
        for p in points[1:]:
            path.lineTo(*p)
        path.closePath()
        return path

    def barrel(self, family, color, radius, start, end, y, x=0, sides=16, end_radius=None):
        """A cylinder pointing forwards, between two forward distances."""
        geometry = three.CylinderGeometry.new(
            radius if end_radius is None else end_radius, radius, end - start,
            max(6, round(sides * self.detail)))
        self.add(family, color, geometry, (x, y, -(start + end) / 2), (-pi / 2, 0, 0))

    def tube(self, family, color, outer, inner, length, at, sides=20):
        """A hollow ring you can look through, along z."""
        shape = three.Shape.new()
        shape.absarc(0, 0, outer, 0, 2 * pi, False)
        hole = three.Path.new()
        hole.absarc(0, 0, inner, 0, 2 * pi, True)
        shape.holes.push(hole)
        geometry = three.ExtrudeGeometry.new(
            shape, js(depth=length, bevelEnabled=False, curveSegments=max(6, round(sides * self.detail))))
        geometry.translate(0, 0, -length / 2)
        self.add(family, color, geometry, at)

    def ball(self, family, color, radii, at, rot=(0, 0, 0), detail=14, cover=pi):
        """An ellipsoid. `cover` below pi leaves the bottom open, as on a helmet."""
        detail = max(6, round(detail * self.detail))
        geometry = three.SphereGeometry.new(1, detail, max(4, detail * 2 // 3), 0, 2 * pi, 0, cover)
        self.add(family, color, geometry, at, rot, radii)

    def limb(self, family, color, a, b, ra, rb, sides=12, joints=True):
        """A tapered, round-ended cylinder from a to b."""
        around = max(5, round(sides * self.detail))
        start, end = three.Vector3.new(*a), three.Vector3.new(*b)
        axis = end.clone().sub(start)
        length = axis.length()
        turn = three.Quaternion.new().setFromUnitVectors(
            three.Vector3.new(0, 1, 0), axis.normalize())
        middle = [(p + q) / 2 for p, q in zip(a, b)]
        self._add(family, color, three.CylinderGeometry.new(rb, ra, length, around, 1, joints),
                  middle, turn)
        if joints:
            self.ball(family, color, (ra, ra, ra), a, detail=sides)
            self.ball(family, color, (rb, rb, rb), b, detail=sides)

    # ---- result ---------------------------------------------------------

    def build(self, surfaces, shadow=False):
        group = three.Group.new()
        for family, columns in self.data.items():
            geometry = three.BufferGeometry.new()
            for name, size, values in zip(("position", "normal", "uv", "color"), (3, 3, 2, 3), columns):
                attribute = three.Float32BufferAttribute.new(len(values), size)
                attribute.array.assign(values)
                geometry.setAttribute(name, attribute)
            m = three.Mesh.new(geometry, surfaces.materials[family])
            m.receiveShadow = shadow
            m.castShadow = shadow and family in ("cloth", "matte")  # The large shapes
            group.add(m)
        return group
