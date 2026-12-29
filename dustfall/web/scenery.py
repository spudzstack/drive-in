"""Sky, light, ground and the arena's props."""

import random
from math import cos, pi, sin

from .. import arena
from .builder import Builder
from .cinema import AMBER, TEAL, marquee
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
    ctx.fillStyle = "#6d6a68"
    ctx.fillRect(0, 0, s, s)
    _speckle(ctx, s, 2500, 0.13)
    ctx.strokeStyle = "rgba(18,16,16,.55)"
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
uniform vec3 moon;
uniform float light;
varying vec3 vDir;

float hash(vec3 p) {
  return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}

void main() {
  vec3 d = normalize(vDir);
  vec3 col = mix(vec3(0.020, 0.050, 0.070), vec3(0.002, 0.005, 0.014), smoothstep(-0.02, 0.55, d.y));
  col += vec3(0.10, 0.035, 0.012) * exp(-max(d.y, 0.0) * 9.0);  // Glow of a far-off town

  vec3 cell = floor(d * 170.0);
  float star = step(0.9965, hash(cell));
  float shape = smoothstep(0.42, 0.0, length(fract(d * 170.0) - 0.5));
  col += vec3(0.75, 0.85, 1.0) * star * shape * (0.25 + hash(cell + 7.0)) * smoothstep(0.04, 0.3, d.y);

  float m = max(dot(d, moon), 0.0);
  vec3 across = normalize(cross(moon, vec3(0.0, 1.0, 0.0)));
  vec2 face = vec2(dot(d, across), dot(d, cross(across, moon))) * 24.0;
  float craters = 0.82 + 0.18 * sin(face.x * 7.0 + sin(face.y * 9.0)) * sin(face.y * 6.0 + 1.0);
  col += vec3(0.16, 0.24, 0.34) * pow(m, 60.0) * 0.5;
  col = mix(col, vec3(0.80, 0.88, 0.95) * craters, smoothstep(0.9982, 0.9986, m));
  gl_FragColor = vec4(col * light, 1.0);
  #include <colorspace_fragment>
}"""

class Lights:
    """The lamps, neon and cinema, which the Usher can put out.

    Lights are dimmed to zero rather than hidden: changing how many there are would make
    the browser rebuild every material, with a visible stutter.
    """

    def __init__(self, cinema, sky, fog, natural):
        self.sky = sky
        self.fog = fog
        self.natural = natural  # The moon and the night sky
        self.lamps = []  # (light, its strength, bulb)
        self.neon = []  # (light, its strength)
        self.tubes = None
        self.dead = three.MeshBasicMaterial.new(js(color="#0b0d0f"))
        self.board = cinema.getObjectByName("marquee")
        self.usual_sign = self.board.material
        self.boss_signs = {
            "usher": marquee("TONIGHT ONLY", "THE USHER", "PLEASE STAY SEATED"),
            "projectionist": marquee("FINAL REEL", "THE PROJECTIONIST", "NO REFUNDS"),
        }
        parts = [cinema.children[i] for i in range(cinema.children.length)]
        self.signs = [(part, part.material) for part in parts if getattr(part.material, "isMeshBasicMaterial", False)]
        self.shown = None

    def update(self, lamps, power, boss):
        """Match the simulation (`boss` is a kind or None), doing nothing unless something has changed."""
        state = (*lamps, power, boss)
        if state == self.shown:
            return
        self.shown = state
        for lit, (light, strength, bulb) in zip(lamps, self.lamps):
            light.intensity = strength if lit else 0
            bulb.visible = lit
        for light, strength in self.neon:
            light.intensity = strength if power else 0
        self.tubes.visible = power
        # Without power, clouds cover the moon as well
        for light, strength in self.natural:
            light.intensity = strength * (1 if power else 0.2)
        self.sky.light.value = 1 if power else 0.3
        self.fog.color.set("#0b161d" if power else "#04080b")
        for part, material in self.signs:
            part.material = material if power else self.dead
        if power:
            self.board.material = self.boss_signs.get(boss, self.usual_sign)


def build(scene, surfaces, cinema, shadow_size=2048):
    scene.fog = three.Fog.new("#0b161d", 22, 170)
    moon_position = (-38, 34, -30)

    sky = js(moon=js(value=three.Vector3.new(*moon_position).normalize()), light=js(value=1))
    scene.add(three.Mesh.new(
        three.SphereGeometry.new(300, 32, 16),
        three.ShaderMaterial.new(js(
            side=three.BackSide, depthWrite=False,
            uniforms=sky,
            vertexShader=SKY_VERTEX, fragmentShader=SKY_FRAGMENT,
        )),
    ))

    ambient = three.HemisphereLight.new("#6f97b8", "#2a211c", 1.25)
    scene.add(ambient)
    moon = three.DirectionalLight.new("#a9c9f2", 1.7)
    moon.position.set(*moon_position)
    moon.castShadow = True
    moon.shadow.mapSize.set(shadow_size, shadow_size)
    moon.shadow.normalBias = 0.05
    camera = moon.shadow.camera
    camera.left = camera.bottom = -38
    camera.right = camera.top = 38
    camera.near, camera.far = 1, 120
    scene.add(moon)

    def flat(size, material, y):
        plane = three.Mesh.new(three.PlaneGeometry.new(size, size), material)
        plane.rotation.x = -pi / 2
        plane.position.y = y
        scene.add(plane)
        return plane

    standard = three.MeshStandardMaterial
    flat(700, standard.new(js(color="#2b2622", roughness=1)), -0.05)
    size = arena.HALF * 2
    ground = _texture(512, _paint_ground, (size / 4, size / 4))
    # Slightly glossy, so lamps and neon leave streaks on the damp ground
    flat(size, standard.new(js(map=ground, roughness=0.48, metalness=0.15)), 0).receiveShadow = True

    _build_props(scene)
    _build_horizon(scene)
    lights = Lights(cinema, sky, scene.fog, ((moon, 1.7), (ambient, 1.25)))
    _build_lights(scene, surfaces, lights)

    cinema.position.set(5, 0, -30.5)
    cinema.scale.setScalar(1.7)
    scene.add(cinema)
    return lights


def _build_lights(scene, surfaces, lights):
    def point(color, strength, reach, position):
        light = three.PointLight.new(color, strength, reach)
        light.position.set(*position)
        scene.add(light)
        return light, strength

    b = Builder(0.7)
    glass = three.SphereGeometry.new(1, 12, 8)
    warm = three.MeshBasicMaterial.new(js(color="#ffdca6"))
    for x, z, turn in arena.LAMPS:
        out_x, out_z = sin(turn), cos(turn)
        b.rounded("matte", "#14181b", (0.5, 0.16, 0.5), (x + out_x * 0.2, 4.28, z + out_z * 0.2), (0, turn, 0), 0.04)
        bulb = mesh(glass, warm, (x + out_x * 0.25, 4.14, z + out_z * 0.25), (0.17, 0.13, 0.17))
        scene.add(bulb)
        lights.lamps.append((*point("#ffb566", 85, 21, (x + out_x * 1.2, 3.9, z + out_z * 1.2)), bulb))
    scene.add(b.build(surfaces))

    # Neon tubes along the tops of some containers: (index in PROPS, colour)
    b = Builder(0.7)
    for index, color in ((0, "#ff3b2a"), (1, TEAL), (2, AMBER), (6, "#54ff2a"), (10, TEAL), (11, "#ff3b2a")):
        _kind, x, z, width, depth, height = arena.PROPS[index]
        w, d = width / 2 + 0.03, depth / 2 + 0.03
        corners = [(-w, -d), (w, -d), (w, d), (-w, d), (-w, -d)]
        for (ax, az), (bx, bz) in zip(corners, corners[1:]):
            b.limb("glow", color, (x + ax, height - 0.13, z + az), (x + bx, height - 0.13, z + bz), 0.028, 0.028, 7, joints=False)
    lights.tubes = b.build(surfaces)
    scene.add(lights.tubes)

    lights.neon = [
        point(TEAL, 34, 15, (-3.8, 2.4, 2)),
        point("#ff4a30", 30, 15, (0, 2.4, -9.5)),
        point("#ffc070", 110, 26, (5, 8, -23)),  # Spill from the cinema
    ]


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
    soil = three.MeshStandardMaterial.new(js(color="#3a2a20", roughness=1))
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
    rock = three.MeshStandardMaterial.new(js(color="#1a242c", roughness=1, flatShading=True))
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
