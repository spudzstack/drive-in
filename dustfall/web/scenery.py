"""Sky, light and ground around the drive-in."""

import random
from math import cos, pi, sin

from .. import arena
from .builder import Builder
from .drivein import NEON, DriveIn
from .interop import document, js, mesh, three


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
    ctx.fillStyle = "#6b6058"
    ctx.fillRect(0, 0, s, s)
    _speckle(ctx, s, 3200, 0.14)
    ctx.lineCap = "round"
    for _ in range(5):  # Cracks
        x, y = random.random() * s, random.random() * s
        drift = random.uniform(-22, 22), random.uniform(-22, 22)
        ctx.strokeStyle = "rgba(20,14,10,.5)"
        ctx.lineWidth = random.uniform(1, 3)
        ctx.beginPath()
        ctx.moveTo(x, y)
        for _ in range(9):
            x, y = x + drift[0] + random.uniform(-9, 9), y + drift[1] + random.uniform(-9, 9)
            ctx.lineTo(x, y)
        ctx.stroke()


def _paint_fence(ctx, s):
    """Old planks with flaking paint. The texture is four metres wide and the fence's full height."""
    for i in range(8):
        shade = random.randint(74, 104)
        ctx.fillStyle = f"rgb({shade},{int(shade * .74)},{int(shade * .55)})"
        ctx.fillRect(i * s / 8, 0, s / 8, s)
        ctx.fillStyle = "rgba(0,0,0,.6)"
        ctx.fillRect(i * s / 8, 0, 4, s)
        for _ in range(9):
            ctx.fillStyle = f"rgba(0,0,0,{random.uniform(.05, .2):.2f})"
            ctx.fillRect((i + random.random()) * s / 8, random.random() * s, 2, random.uniform(20, 120))
    for _ in range(60):
        ctx.fillStyle = f"rgba(150,34,24,{random.uniform(.1, .35):.2f})"
        ctx.fillRect(random.random() * s, random.random() * s, random.uniform(4, 24), random.uniform(10, 60))
    ctx.fillStyle = "rgba(0,0,0,.35)"
    ctx.fillRect(0, s * 0.18, s, 14)
    ctx.fillRect(0, s * 0.78, s, 14)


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

float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(vec3(i, 0.0)), hash(vec3(i + vec2(1.0, 0.0), 0.0)), f.x),
             mix(hash(vec3(i + vec2(0.0, 1.0), 0.0)), hash(vec3(i + vec2(1.0, 1.0), 0.0)), f.x), f.y);
}

float cloud(vec2 p) {
  return noise(p) * 0.52 + noise(p * 2.1 + 5.0) * 0.27 + noise(p * 4.3 + 9.0) * 0.14 + noise(p * 8.9) * 0.07;
}

void main() {
  vec3 d = normalize(vDir);
  vec3 col = mix(vec3(0.020, 0.050, 0.070), vec3(0.002, 0.005, 0.014), smoothstep(-0.02, 0.55, d.y));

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

  // The county is on fire: glowing clouds low down, black smoke above them
  float up = max(d.y, 0.0);
  vec2 p = d.xz / (up + 0.32) * 2.2;
  float c = cloud(p + vec2(noise(p * 0.9), noise(p * 0.9 + 3.0)) * 1.2);
  float low = exp(-up * 3.9);
  float smoke = smoothstep(0.30, 0.62, c) * smoothstep(0.75, 0.15, up);
  col = mix(col, vec3(0.018, 0.010, 0.012), smoke * 0.85);
  vec3 fire = mix(vec3(0.40, 0.020, 0.006), vec3(1.0, 0.23, 0.025), smoothstep(0.38, 0.72, c));
  col += fire * low * smoothstep(0.26, 0.66, c + low * 0.16) * 0.95;
  gl_FragColor = vec4(col * light, 1.0);
  #include <colorspace_fragment>
}"""

class Lights:
    """The lamps, neon and movie, which the Usher can put out.

    Lights are dimmed to zero rather than hidden: changing how many there are would make
    the browser rebuild every material, with a visible stutter.
    """

    def __init__(self, lot, sky, fog, natural):
        self.lot = lot
        self.sky = sky
        self.fog = fog
        self.natural = natural  # The moon and the night sky
        self.lamps = []  # (light, its strength, bulb)
        self.neon = []  # (light, its strength)
        self.dead = three.MeshBasicMaterial.new(js(color="#0b0d0f"))
        self.shown = None
        self.film = None

    def update(self, lamps, power, boss, dt=0):
        """Match the simulation (`boss` is a kind or None), doing nothing unless something has changed."""
        self.lot.time += dt
        film = self.lot.show_film(boss) if power else self.dead
        if film is not self.film:
            self.film = film
            self.lot.screen.material = film
        state = (*lamps, power)
        if state == self.shown:
            return
        self.shown = state
        for lit, (light, strength, bulb) in zip(lamps, self.lamps):
            light.intensity = strength if lit else 0
            bulb.visible = lit
        for light, strength in self.neon:
            light.intensity = strength if power else 0
        self.lot.tubes.visible = self.lot.beam.visible = power
        # Without power, smoke covers the moon and the fires as well
        for light, strength in self.natural:
            light.intensity = strength * (1 if power else 0.2)
        self.sky.light.value = 1 if power else 0.12
        self.fog.color.set("#1d100e" if power else "#070506")
        for part, material in self.lot.glowing:
            part.material = material if power else self.dead


def build(scene, surfaces, shadow_size=2048):
    scene.fog = three.Fog.new("#1d100e", 26, 170)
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

    ambient = three.HemisphereLight.new("#7f8fb0", "#4a2416", 1.35)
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

    _build_fence(scene)
    lights = Lights(DriveIn(scene, surfaces), sky, scene.fog, ((moon, 1.7), (ambient, 1.35)))
    _build_lights(scene, surfaces, lights)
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

    lights.neon = [
        point(NEON, 60, 20, (7.2, 3.3, 1)),  # The diner's canopy
        point("#ffb04a", 26, 13, (3.2, 2.2, 13.8)),  # Tickets
        point("#a9cfe6", 190, 34, (0, 9, -23)),  # The movie
    ]


def _build_fence(scene):
    unit = three.BoxGeometry.new(1, 1, 1)
    planks = three.MeshStandardMaterial.new(js(map=_texture(512, _paint_fence, (13, 1)), roughness=0.95))
    for _kind, x, z, width, depth, height in arena.PERIMETER:
        wall = mesh(unit, planks, (x, height / 2, z), (width, height, depth), shadow=True)
        wall.receiveShadow = True
        scene.add(wall)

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
