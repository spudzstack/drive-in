"""Sky, light, ground and the arena's props."""

import random
from math import cos, pi, sin

from .. import arena
from .interop import document, js, mesh, three

CONTAINER_COLORS = ["#b8492f", "#2f7f83", "#d29a36", "#53708a"]


def _texture(size, paint, repeat=(1, 1)):
    canvas = document.createElement("canvas")
    canvas.width = canvas.height = size
    paint(canvas.getContext("2d"), size)
    texture = three.CanvasTexture.new(canvas)
    texture.wrapS = texture.wrapT = three.RepeatWrapping
    texture.repeat.set(*repeat)
    texture.colorSpace = three.SRGBColorSpace
    texture.anisotropy = 8
    return texture


def _speckle(ctx, size, count, strength):
    for _ in range(count):
        v = random.choice((0, 255))
        ctx.fillStyle = f"rgba({v},{v},{v},{random.random() * strength:.3f})"
        ctx.fillRect(random.random() * size, random.random() * size,
                     1 + random.random() * 4, 1 + random.random() * 4)


def _paint_ground(ctx, s):
    ctx.fillStyle = "#9a7458"
    ctx.fillRect(0, 0, s, s)
    _speckle(ctx, s, 2500, 0.13)
    ctx.strokeStyle = "rgba(50,28,20,.4)"
    ctx.lineWidth = 3
    ctx.strokeRect(0, 0, s, s)


def _paint_container(ctx, s):
    ctx.fillStyle = "#ffffff"
    ctx.fillRect(0, 0, s, s)
    for x in range(0, s, 32):
        ctx.fillStyle = "rgba(0,0,0,.3)"
        ctx.fillRect(x, 0, 9, s)
        ctx.fillStyle = "rgba(0,0,0,.1)"
        ctx.fillRect(x + 9, 0, 6, s)
    _speckle(ctx, s, 700, 0.15)
    ctx.fillStyle = "rgba(0,0,0,.42)"
    ctx.fillRect(0, 0, s, 10)
    ctx.fillRect(0, s - 12, s, 12)


def _paint_crate(ctx, s):
    ctx.fillStyle = "#c7a066"
    ctx.fillRect(0, 0, s, s)
    _speckle(ctx, s, 700, 0.12)
    ctx.strokeStyle = "rgba(60,34,16,.75)"
    ctx.lineWidth = 22
    ctx.strokeRect(8, 8, s - 16, s - 16)
    ctx.lineWidth = 14
    ctx.beginPath()
    ctx.moveTo(16, 16)
    ctx.lineTo(s - 16, s - 16)
    ctx.stroke()


def _paint_wall(ctx, s):
    ctx.fillStyle = "#a3978c"
    ctx.fillRect(0, 0, s, s)
    _speckle(ctx, s, 1200, 0.12)
    ctx.strokeStyle = "rgba(40,30,30,.45)"
    ctx.lineWidth = 4
    ctx.strokeRect(0, 0, s, s)


SKY_VERTEX = """
varying vec3 vDir;
void main() {
  vDir = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}"""

SKY_FRAGMENT = """
uniform vec3 sun;
varying vec3 vDir;
void main() {
  vec3 d = normalize(vDir);
  vec3 col = mix(vec3(0.62, 0.23, 0.10), vec3(0.03, 0.10, 0.16), smoothstep(-0.02, 0.5, d.y));
  float s = max(dot(d, sun), 0.0);
  col += vec3(1.0, 0.4, 0.12) * pow(s, 12.0) * 0.45;
  col += vec3(1.0, 0.8, 0.5) * smoothstep(0.996, 0.998, s);
  gl_FragColor = vec4(col, 1.0);
  #include <colorspace_fragment>
}"""


def build(scene):
    scene.fog = three.Fog.new("#c98058", 35, 190)
    sun_position = (-38, 30, -30)

    sun_direction = three.Vector3.new(*sun_position).normalize()
    scene.add(three.Mesh.new(
        three.SphereGeometry.new(300, 32, 16),
        three.ShaderMaterial.new(js(
            side=three.BackSide, depthWrite=False,
            uniforms=js(sun=js(value=sun_direction)),
            vertexShader=SKY_VERTEX, fragmentShader=SKY_FRAGMENT,
        )),
    ))

    scene.add(three.HemisphereLight.new("#a9cbd6", "#8a5238", 1.7))
    sun = three.DirectionalLight.new("#ffc48a", 3.2)
    sun.position.set(*sun_position)
    sun.castShadow = True
    sun.shadow.mapSize.set(2048, 2048)
    sun.shadow.normalBias = 0.05
    camera = sun.shadow.camera
    camera.left = camera.bottom = -38
    camera.right = camera.top = 38
    camera.near, camera.far = 1, 120
    scene.add(sun)

    def flat(size, material, y):
        plane = three.Mesh.new(three.PlaneGeometry.new(size, size), material)
        plane.rotation.x = -pi / 2
        plane.position.y = y
        scene.add(plane)
        return plane

    standard = three.MeshStandardMaterial
    flat(700, standard.new(js(color="#8f5f42", roughness=1)), -0.05)
    size = arena.HALF * 2
    ground = _texture(512, _paint_ground, (size / 4, size / 4))
    flat(size, standard.new(js(map=ground, roughness=1)), 0).receiveShadow = True

    _build_props(scene)
    _build_horizon(scene)


def _build_props(scene):
    standard = three.MeshStandardMaterial
    unit = three.BoxGeometry.new(1, 1, 1)
    container_map = _texture(256, _paint_container)
    containers = [
        standard.new(js(color=c, map=container_map, roughness=0.75, metalness=0.1))
        for c in CONTAINER_COLORS
    ]
    materials = {
        "crate": standard.new(js(map=_texture(256, _paint_crate), roughness=0.9)),
        "wall": standard.new(js(map=_texture(256, _paint_wall), roughness=0.95)),
    }
    perimeter = standard.new(js(map=_texture(256, _paint_wall, (12, 1)), roughness=0.95))

    used = 0
    for shape in arena.PROPS + arena.PERIMETER:
        kind, x, z, width, depth, height = shape
        if kind == "container":
            material = containers[used % len(containers)]
            used += 1
        else:
            material = perimeter if shape in arena.PERIMETER else materials[kind]
        prop = mesh(unit, material, (x, height / 2, z), (width, height, depth), shadow=True)
        prop.receiveShadow = True
        scene.add(prop)

    # Broken earth where zombies climb out
    grave = three.CircleGeometry.new(1.25, 9)
    soil = three.MeshStandardMaterial.new(js(color="#3d261a", roughness=1))
    clod = three.DodecahedronGeometry.new(1, 0)
    for x, z in arena.SPAWNS:
        pad = mesh(grave, soil, (x, 0.02, z))
        pad.rotation.x = -pi / 2
        pad.receiveShadow = True
        scene.add(pad)
        for i in range(7):
            angle, size = i * 0.9 + random.random() * 0.5, random.uniform(0.1, 0.22)
            scene.add(mesh(clod, soil, (x + cos(angle) * 1.2, size * 0.3, z + sin(angle) * 1.2),
                           (size * 1.4, size, size)))


def _build_horizon(scene):
    rock = three.MeshStandardMaterial.new(js(color="#7a4a3a", roughness=1, flatShading=True))
    for i in range(18):
        angle = i / 18 * 2 * pi + random.random() * 0.2
        distance = random.uniform(110, 170)
        height, radius = random.uniform(14, 38), random.uniform(10, 26)
        mesa = mesh(
            three.CylinderGeometry.new(radius * 0.75, radius, height, 7), rock,
            (cos(angle) * distance, height / 2 - 1, sin(angle) * distance),
        )
        mesa.rotation.y = random.random() * 3
        scene.add(mesa)
