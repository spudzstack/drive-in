"""Connects the simulation to the browser: input, frame loop and events."""

from math import cos, hypot, sin

from pyodide.ffi import create_proxy

from ..config import EYE_HEIGHT
from ..simulation import Controls, World
from . import scenery
from .audio import Audio
from .effects import Effects
from .hud import Hud
from .interop import document, element, js, on, three, window
from .guns import ViewModel
from .models import Models

GAME_KEYS = {"KeyW", "KeyA", "KeyS", "KeyD", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight",
             "Space", "ShiftLeft", "ShiftRight", "KeyR", "Digit1", "Digit2", "Digit3"}
LOOK_SPEED = 0.0022
DUST, CLOTH, FIRE = (0.36, 0.2, 0.12), (0.12, 0.1, 0.07), (1, 0.6, 0.2)
MAX_BODIES = 8


def load_number(key, default):
    try:
        return float(window.localStorage.getItem(f"dustfall.{key}") or default)
    except Exception:  # Storage can be blocked or hold something unexpected
        return default


def save_number(key, value):
    try:
        window.localStorage.setItem(f"dustfall.{key}", str(value))
    except Exception:
        pass


class App:
    def __init__(self):
        self.canvas = element("game")
        self.renderer = three.WebGLRenderer.new(js(canvas=self.canvas, antialias=True))
        self.renderer.setPixelRatio(min(window.devicePixelRatio, 2))
        self.renderer.shadowMap.enabled = True
        self.renderer.autoClear = False
        self.scene = three.Scene.new()
        self.camera = three.PerspectiveCamera.new(78, 1, 0.05, 600)
        self.camera.rotation.order = "YXZ"
        scenery.build(self.scene)
        self.muzzle_light = three.PointLight.new("#ffc070", 0, 12)
        self.scene.add(self.muzzle_light)

        self.models = Models(self.renderer)
        self.view_model = ViewModel(self.models.surfaces)
        self.effects = Effects(self.scene)
        self.hud = Hud()
        self.sensitivity = load_number("sensitivity", 1.0)
        self.audio = Audio(load_number("volume", 0.5))
        self.best = int(load_number("best", 0))

        self.keys = set()
        self.trigger = False
        self.trigger_pulled = False
        self.playing = False
        self.lock_works = False  # Has mouse capture ever succeeded?
        self.last_time = None
        self.views = {}  # simulation id -> SoldierView or mesh
        self.bodies = []  # Soldiers playing their death animation
        self.new_game()
        self._bind_input()

    def new_game(self):
        for view in [*self.views.values(), *self.bodies]:
            self._remove(view)
        self.views = {}
        self.bodies = []
        self.world = World()
        self.view_model.show(self.world.weapon.id)

    def run(self):
        self.resize()
        self.hud.menu("Dustfall", "Hold the yard. Every wave is bigger than the last.", "Start")
        self.frame_proxy = create_proxy(self.frame)
        window.requestAnimationFrame(self.frame_proxy)

    # ---- input ----------------------------------------------------------

    def _bind_input(self):
        on(window, "resize", lambda _e: self.resize())
        on(window, "keydown", self.on_key_down)
        on(window, "keyup", lambda e: self.keys.discard(e.code))
        on(window, "blur", lambda _e: self.pause())
        on(document, "mousemove", self.on_mouse_move)
        on(document, "pointerlockchange", self.on_lock_change)
        on(self.canvas, "mousedown", self.on_mouse_down)
        on(window, "mouseup", self.on_mouse_up)
        on(self.canvas, "contextmenu", lambda e: e.preventDefault())
        on(window, "wheel", self.on_wheel)
        on(element("play"), "click", lambda _e: self.play())
        on(element("restart"), "click", lambda _e: self.play(restart=True))

        for name, apply in (("sensitivity", self.set_sensitivity), ("volume", self.set_volume)):
            slider = element(name)
            slider.value = str(getattr(self, name) if name == "sensitivity" else self.audio.volume)
            on(slider, "input", lambda e, apply=apply: apply(float(e.target.value)))

    def set_sensitivity(self, value):
        self.sensitivity = value
        save_number("sensitivity", value)

    def set_volume(self, value):
        self.audio.set_volume(value)
        save_number("volume", value)

    def on_key_down(self, e):
        if not self.playing:
            return
        if e.code == "Escape":
            self.pause()
        if e.code not in GAME_KEYS or e.ctrlKey or e.metaKey:
            return
        e.preventDefault()
        self.keys.add(e.code)
        if e.repeat:
            return
        if e.code == "KeyR":
            self.world.reload()
        elif e.code.startswith("Digit"):
            self.world.select(int(e.code[-1]) - 1)

    def on_mouse_move(self, e):
        if self.playing:
            k = LOOK_SPEED * self.sensitivity
            self.world.player.turn(-e.movementX * k, -e.movementY * k)

    def on_mouse_down(self, e):
        if not self.playing or e.button != 0:
            return
        self.trigger = self.trigger_pulled = True
        if not document.pointerLockElement:
            self.capture_mouse()

    def on_mouse_up(self, e):
        if e.button == 0:
            self.trigger = False

    def on_wheel(self, e):
        if self.playing and e.deltaY:
            step = 1 if e.deltaY > 0 else -1
            self.world.select((self.world.current + step) % len(self.world.weapons))

    def on_lock_change(self, _e):
        if document.pointerLockElement:
            self.lock_works = True
        elif self.lock_works:
            self.pause()

    def capture_mouse(self):
        # If the browser refuses, the game still plays with an uncaptured mouse,
        # and the next click on the game tries again.
        try:
            request = self.canvas.requestPointerLock()
            if request:
                request.catch(create_proxy(lambda _error: None))
        except Exception:
            pass

    # ---- state ----------------------------------------------------------

    def play(self, restart=False):
        if restart or self.world.over:
            self.new_game()
        self.audio.unlock()
        self.hud.hide_menu()
        self.playing = True
        self.capture_mouse()

    def _stop(self):
        self.playing = False
        self.keys.clear()
        self.trigger = self.trigger_pulled = False

    def pause(self):
        if self.playing:
            self._stop()
            if document.pointerLockElement:
                document.exitPointerLock()
            self.hud.menu("Paused", f"Wave {self.world.wave or 1}, {self.world.score:,} points",
                          "Resume", restart=True)

    def game_over(self):
        self._stop()
        if document.pointerLockElement:
            document.exitPointerLock()
        w = self.world
        record = w.score > self.best
        if record:
            self.best = w.score
            save_number("best", w.score)
        best = "A new best!" if record else f"Best: {self.best:,}."
        plural = "enemy" if w.kills == 1 else "enemies"
        self.hud.menu("You went down", f"Wave {w.wave}, {w.kills} {plural} down, "
                      f"{w.score:,} points. {best}", "Play again")

    # ---- frame ----------------------------------------------------------

    def resize(self):
        width, height = max(1, window.innerWidth), max(1, window.innerHeight)
        self.renderer.setSize(width, height, False)
        for camera in (self.camera, self.view_model.camera):
            camera.aspect = width / height
            camera.updateProjectionMatrix()

    def controls(self):
        k = self.keys
        c = Controls(
            forward=bool(k & {"KeyW", "ArrowUp"}) - bool(k & {"KeyS", "ArrowDown"}),
            right=bool(k & {"KeyD", "ArrowRight"}) - bool(k & {"KeyA", "ArrowLeft"}),
            sprint=bool(k & {"ShiftLeft", "ShiftRight"}),
            jump="Space" in k,
            fire=self.trigger,
            fire_pressed=self.trigger_pulled,
        )
        self.trigger_pulled = False
        return c

    def frame(self, now):
        window.requestAnimationFrame(self.frame_proxy)
        dt = 0 if self.last_time is None else min((now - self.last_time) / 1000, 0.05)
        self.last_time = now
        if self.playing:
            self.world.step(dt, self.controls())
            self.handle_events()
            self.sync(dt)
            self.effects.update(dt)
            self.hud.update(self.world, dt)
        self.place_camera(dt)
        self.renderer.clear()
        self.renderer.render(self.scene, self.camera)
        if not self.hud.el["hud"].hidden:
            self.renderer.clearDepth()
            self.renderer.render(self.view_model.scene, self.view_model.camera)

    def place_camera(self, dt):
        p = self.world.player
        self.camera.position.set(p.pos[0], p.pos[1] + EYE_HEIGHT, p.pos[2])
        self.camera.rotation.set(min(p.pitch + p.recoil, 1.55), p.yaw, 0)
        if self.playing:
            self.view_model.update(dt, hypot(p.vel[0], p.vel[2]), p.grounded,
                                   self.world.reload_timer > 0)
            self.muzzle_light.intensity = 25 if self.view_model.flash_time > 0 else 0

    def sync(self, dt):
        """Create, move and remove meshes to match the simulation."""
        w = self.world
        alive = set()
        for enemy in w.enemies:
            alive.add(enemy.id)
            if enemy.id not in self.views:
                self.views[enemy.id] = view = self.models.enemy(enemy.kind)
                self.scene.add(view.root)
            self.views[enemy.id].update(enemy, dt)
        for bolt in w.bolts:
            alive.add(bolt.id)
            if bolt.id not in self.views:
                self.views[bolt.id] = self.models.bolt(bolt)
                self.scene.add(self.views[bolt.id])
            self.views[bolt.id].position.set(*bolt.pos)
        for item in w.pickups:
            alive.add(item.id)
            if item.id not in self.views:
                self.views[item.id] = self.models.pickup(item.kind)
                self.scene.add(self.views[item.id])
            view = self.views[item.id]
            view.position.set(item.pos[0], 0.6 + sin(item.life * 3) * 0.1, item.pos[2])
            view.rotation.y = item.life * 2
            view.visible = item.life > 5 or item.life * 6 % 1 > 0.4  # Blinks before it expires
        for body in [b for b in self.bodies if not b.fall(dt)]:
            self.bodies.remove(body)
            self._remove(body)
        for gone in self.views.keys() - alive:
            self._remove(self.views.pop(gone))

    def _remove(self, view):
        self.scene.remove(getattr(view, "root", view))

    # ---- simulation events ----------------------------------------------

    def handle_events(self):
        events, self.world.events = self.world.events, []
        for name, *args in events:
            getattr(self, f"on_{name}")(*args)

    def on_shot(self, weapon, impacts):
        self.audio.shot(weapon)
        self.view_model.fired()
        p = self.world.player
        x, y, z = p.eye
        dx, dy, dz = p.aim()
        rx, rz = cos(p.yaw), -sin(p.yaw)
        muzzle = (x + dx * 0.9 + rx * 0.22, y + dy * 0.9 - 0.16, z + dz * 0.9 + rz * 0.22)
        self.muzzle_light.position.set(*muzzle)
        few = len(impacts) > 1
        for end, hit_enemy in impacts:
            self.effects.tracer(muzzle, end)
            if hit_enemy:
                self.effects.burst(end, CLOTH, 2 if few else 5, 2)
            else:
                self.effects.burst(end, DUST, 2 if few else 4, 2)

    def on_hit(self, enemy_id, head, killed):
        self.audio.hit(head)
        self.hud.hit(killed, head)
        view = self.views.get(enemy_id)
        if view:
            view.hit()

    def on_killed(self, enemy_id, kind, pos, points, head):
        self.audio.fall()
        self.effects.burst((pos[0], 0.1, pos[2]), DUST, 10, 2)
        body = self.views.pop(enemy_id, None)
        if body:
            body.die()
            self.bodies.append(body)
            if len(self.bodies) > MAX_BODIES:
                self._remove(self.bodies.pop(0))
        self.hud.feed(f"+{points} {kind.capitalize()}{' headshot' if head else ''}")

    def on_spawn(self, pos):
        self.effects.burst((pos[0], 0.2, pos[2]), DUST, 10, 3)

    def on_melee(self, enemy_id):
        if enemy_id in self.views:
            self.views[enemy_id].lunge = 1

    def on_enemy_shot(self, _id, distance, muzzle):
        self.effects.burst(muzzle, FIRE, 3, 1.5)
        if distance < 22:
            self.audio.enemy_shot()

    def on_bolt_hit(self, pos):
        self.effects.burst(pos, FIRE, 4, 2)

    def on_hurt(self, angle):
        self.audio.hurt()
        self.hud.hurt(angle)

    def on_game_over(self):
        self.game_over()

    def on_select(self, weapon):
        self.view_model.show(weapon)

    def on_reload(self):
        self.audio.reload()

    def on_reloaded(self):
        self.audio.reloaded()

    def on_empty(self):
        self.audio.empty()

    def on_pickup(self, kind):
        self.audio.pickup()
        self.hud.feed("+25 health" if kind == "health" else "+ Ammo")

    def on_wave(self, number):
        self.audio.wave()
        self.hud.banner(f"Wave {number}")

    def on_wave_clear(self, number):
        self.audio.pickup()
        self.hud.banner(f"Wave {number} cleared", 2.5)
