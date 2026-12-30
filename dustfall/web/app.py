"""Connects the simulation to the browser: input, frame loop and events."""

import random
from math import atan, cos, degrees, hypot, radians, sin, tan

from pyodide.ffi import create_proxy

from .. import arena
from ..assist import aim_help
from ..config import BEAM_CHARGE, BEAM_TIME, BOSS_EVERY, EYE_HEIGHT, WEAPONS
from ..simulation import Controls, World
from . import scenery
from .audio import Audio
from .effects import Effects
from .giant import GiantEffects
from .hud import Hud
from .interop import document, element, js, on, three, window
from .guns import ViewModel
from .menu import Menu
from .models import Models
from .presence import Presence
from .quality import Quality
from .radio import Radio
from .titlescreen import TitleScreen
from .touch import Touch, fill_screen, touch_first

GAME_KEYS = {"KeyW", "KeyA", "KeyS", "KeyD", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight",
             "Space", "ShiftLeft", "ShiftRight", "KeyR", *(f"Digit{i + 1}" for i in range(len(WEAPONS)))}
LOOK_SPEED = 0.0022
TOUCH_LOOK_SPEED = 0.0055
FIELD_OF_VIEW = 78
NARROWEST_VIEW = 60  # Side to side, when a phone is held upright
WIDEST_VIEW = 100  # Up and down
KEY_TURN_SPEED = 2.2  # radians per second with the arrow keys
EDGE_TURN_SPEED = 3.2  # and at the edge of the window, when the mouse is not captured
EDGE_ZONE = 0.2  # share of the window's width
DUST, BLOOD, ACID = (0.36, 0.2, 0.12), (0.2, 0.012, 0.01), (0.3, 1, 0.05)
SPARKS = (1, 0.75, 0.35)
MAX_BODIES = 8
VICTORY_DELAY = 3.2  # Time to watch the boss fall
FLASHLIGHT = 17
BOSS_HINTS = {
    "usher": "Keep your flashlight on him. It slows him down",
    "projectionist": "Shoot the lamp in his chest when it opens. Jump the shockwaves",
}


# Saved scores and options keep the game's first name, "dustfall", so players don't lose them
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


def apple_graphics(renderer):
    """Baked reflections can come out as garbage here: an iPhone 17 Pro Max drew neon white and green models."""
    gl = renderer.getContext()
    info = gl.getExtension("WEBGL_debug_renderer_info")
    return "Apple" in str(gl.getParameter(info.UNMASKED_RENDERER_WEBGL if info else gl.RENDERER))


class App:
    def __init__(self):
        self.canvas = element("game")
        self.renderer = three.WebGLRenderer.new(js(canvas=self.canvas, antialias=True))
        phone = touch_first()
        ratio = min(window.devicePixelRatio, 1.5 if phone else 2)
        self.renderer.setPixelRatio(ratio)
        self.quality = Quality(ratio, self.renderer.setPixelRatio, window.devicePixelRatio) if phone else None
        self.renderer.shadowMap.enabled = True
        self.renderer.shadowMap.autoUpdate = not phone  # Phones redraw shadows every other frame
        self.renderer.autoClear = False
        self.scene = three.Scene.new()
        self.camera = three.PerspectiveCamera.new(FIELD_OF_VIEW, 1, 0.05, 600)
        self.fov = FIELD_OF_VIEW
        self.camera.rotation.order = "YXZ"
        self.muzzle_light = three.PointLight.new("#ffc070", 0, 12)
        self.scene.add(self.muzzle_light)

        self.models = Models(self.renderer, reflective=not phone and not apple_graphics(self.renderer))
        self.lights = scenery.build(self.scene, self.models.surfaces, 1024 if phone else 2048)
        self.flashlight = three.SpotLight.new(
            "#fff1d8", FLASHLIGHT, 40, 0.44, 0.65, 0.5)  # Fades slowly, so close things are not washed out
        self.scene.add(self.flashlight)
        self.scene.add(self.flashlight.target)
        self.view_model = ViewModel(self.models.surfaces)
        self.effects = Effects(self.scene)
        self.giant_effects = GiantEffects(self.scene)
        self.hud = Hud()
        self.sensitivity = load_number("sensitivity", 1.0)
        self.audio = Audio(load_number("volume", 0.5))
        self.radio = Radio(self.audio, load_number("music", 0.6))
        self.best = int(load_number("best", 0))
        self.presence = Presence(self.audio, self.hud.feed, self.radio.hush)
        self.first_wave = self.requested_wave()

        self.keys = set()
        self.trigger = False
        self.trigger_pulled = False
        self.aiming = False
        self.playing = False
        self.on_title = True
        self.groan_timer = 1.0
        self.lock_works = False  # Has mouse capture ever succeeded?
        self.pointer = 0.5  # Horizontal cursor position, 0 to 1
        self.edge_turning = False
        self.last_time = None
        self.shadow_turn = False
        self.views = {}  # simulation id -> ZombieView or mesh
        self.bodies = []  # Zombies playing their death animation
        self.touch = Touch(self.touch_look, self.on_touch_button)
        self.touch_grip = 1  # Slows looking around while on a target
        self.touching = False
        self.use_touch(phone)
        self.title = TitleScreen(self.scene, self.models)
        self.menu = Menu(self.play, lambda: self.play(restart=True), self.show_title)
        self.new_game()
        self._bind_input()

    def new_game(self):
        for view in [*self.views.values(), *self.bodies]:
            self._remove(view)
        self.views = {}
        self.bodies = []
        self.world = World()
        self.world.wave = self.first_wave - 1
        self.victory_timer = 0
        self.beaten = ""
        self.giant_effects.update(None)
        self.presence.reset()
        self.show_lights()
        self.view_model.show(self.world.weapon.id)

    @staticmethod
    def requested_wave():
        """Adding ?wave=10 to the address starts there, for practice. No best score is kept."""
        value = window.URLSearchParams.new(window.location.search).get("wave") or ""
        return min(99, max(1, int(value))) if value.isdecimal() else 1

    def show_lights(self, dt=0):
        w = self.world
        self.lights.update(w.lamps, w.power, w.boss.enemy.kind if w.boss else None, dt)
        self.flashlight.intensity = FLASHLIGHT if w.flashlight else 0

    def run(self):
        self.resize()
        self.renderer.compile(self.scene, self.camera)  # Avoids a stutter on the first frame
        self.show_title()
        self.frame_proxy = create_proxy(self.frame)
        window.requestAnimationFrame(self.frame_proxy)

    # ---- input ----------------------------------------------------------

    def _bind_input(self):
        on(window, "resize", lambda _e: self.resize())
        on(window, "keydown", self.on_key_down)
        on(window, "keyup", lambda e: self.keys.discard(e.code))
        on(window, "blur", lambda _e: self.pause())
        on(document, "visibilitychange", lambda _e: self.on_hidden(document.hidden))
        on(document, "fullscreenchange", lambda _e: None if document.fullscreenElement else self.pause())
        on(window, "touchstart", lambda _e: self.use_touch(True), passive=True)
        on(document, "mousemove", self.on_mouse_move)
        on(document, "pointerlockchange", self.on_lock_change)
        on(document, "pointerlockerror", self.on_lock_error)
        on(self.canvas, "mousedown", self.on_mouse_down)
        on(window, "mouseup", self.on_mouse_up)
        on(self.canvas, "contextmenu", lambda e: e.preventDefault())
        on(window, "wheel", self.on_wheel)

        for name, apply in (("sensitivity", self.set_sensitivity), ("volume", self.set_volume), ("music", self.set_music)):
            slider = element(name)
            slider.value = str({"sensitivity": self.sensitivity, "volume": self.audio.volume, "music": self.radio.volume}[name])
            on(slider, "input", lambda e, apply=apply: apply(float(e.target.value)))

    def on_hidden(self, hidden):
        if hidden:
            self.pause()
        self.audio.sleep(hidden)

    def set_sensitivity(self, value):
        self.sensitivity = value
        save_number("sensitivity", value)

    def set_volume(self, value):
        self.audio.set_volume(value)
        save_number("volume", value)

    def set_music(self, value):
        self.radio.set_volume(value)
        save_number("music", value)

    def on_key_down(self, e):
        if not self.playing:
            self.menu.on_key(e)
            return
        if e.code == "Escape":
            self.pause()
        if e.code not in GAME_KEYS or e.ctrlKey or e.metaKey:
            return
        e.preventDefault()
        self.use_touch(False)
        self.keys.add(e.code)
        if e.repeat:
            return
        if e.code == "KeyR":
            self.world.reload()
        elif e.code.startswith("Digit"):
            self.world.select(int(e.code[-1]) - 1)

    def use_touch(self, touching):
        """Switch between on-screen buttons and the keyboard, following whichever was used last."""
        if touching != self.touching:
            self.touching = touching
            self.hud.use_touch(touching)
            document.body.classList.toggle("touch", touching)
            self.touch.reset()
            self.touch.show(touching and self.playing)

    def touch_look(self, dx, dy):
        k = TOUCH_LOOK_SPEED * self.sensitivity * self.touch_grip / self.zoom()
        self.world.player.turn(-dx * k, -dy * k)

    def on_touch_button(self, action):
        if action == "pause":
            self.pause()
        elif action == "aim":
            self.aiming = not self.aiming
            self.touch.show_aiming(self.aiming)
        elif action == "reload":
            self.world.reload()
        elif action == "swap":
            self.world.select((self.world.current + 1) % len(self.world.weapons))
        elif action.startswith("gun-"):
            self.world.select(int(action[4:]))

    def assist_aim(self, dt):
        self.touch_grip = 1
        if self.touch.looking or self.aiming:
            yaw, pitch, self.touch_grip = aim_help(self.world, dt)
            self.world.player.turn(yaw, pitch)

    def on_mouse_move(self, e):
        if self.playing and not self.touching:
            k = LOOK_SPEED * self.sensitivity / self.zoom()  # Finer control when zoomed in
            self.world.player.turn(-e.movementX * k, -e.movementY * k)
            self.pointer = e.clientX / max(1, window.innerWidth)
            if EDGE_ZONE < self.pointer < 1 - EDGE_ZONE:
                self.edge_turning = True  # Not before, as Start is near the left edge

    def turn_without_mouse(self, dt):
        """Arrow keys, plus the window edges while the cursor cannot be captured."""
        k = self.keys
        right = ("ArrowRight" in k) - ("ArrowLeft" in k)
        up = ("ArrowUp" in k) - ("ArrowDown" in k)
        yaw = right * KEY_TURN_SPEED
        if self.edge_turning and not document.pointerLockElement:
            depth = max(EDGE_ZONE - self.pointer, self.pointer - (1 - EDGE_ZONE), 0) / EDGE_ZONE
            side = 1 if self.pointer > 0.5 else -1
            yaw += side * min(1, depth) * EDGE_TURN_SPEED * self.sensitivity
        if yaw or up:
            scale = dt / self.zoom()
            self.world.player.turn(-yaw * scale, up * KEY_TURN_SPEED * 0.6 * scale)

    def on_mouse_down(self, e):
        if not self.playing or self.touching:
            return
        if e.button == 0:
            self.trigger = self.trigger_pulled = True
        elif e.button == 2:
            self.aiming = True
        if not document.pointerLockElement:
            self.capture_mouse()

    def on_mouse_up(self, e):
        if e.button == 0:
            self.trigger = False
        elif e.button == 2:
            self.aiming = False

    def on_wheel(self, e):
        if self.playing and e.deltaY:
            step = 1 if e.deltaY > 0 else -1
            self.world.select((self.world.current + step) % len(self.world.weapons))

    def on_lock_change(self, _e):
        if document.pointerLockElement:
            self.lock_works = True
        elif self.lock_works:
            self.pause()

    def on_lock_error(self, _e):
        if self.playing:
            self.hud.feed("Mouse not captured. Move it to the edge, or use the arrow keys, to keep turning", 6)

    def capture_mouse(self):
        # If the browser refuses, `turn_without_mouse` takes over and the next click
        # on the game tries again.
        try:
            request = self.canvas.requestPointerLock()
            if request:
                request.catch(create_proxy(lambda _error: None))
        except Exception:
            pass

    # ---- state ----------------------------------------------------------

    def show_title(self):
        self.on_title = True
        self.title.show(True)
        self.hud.el["hud"].hidden = True
        self.new_game()
        self.menu.show("Play", "They come up after dark. Hold the lot.", best=self.best, title_scene=True)

    def play(self, restart=False):
        if restart or self.world.over:
            self.new_game()
        self.audio.unlock()
        self.menu.hide()
        self.hud.el["hud"].hidden = False
        self.on_title = False
        self.title.show(False)
        self.playing = True
        self.edge_turning = False
        if self.quality:
            self.quality.begin()
        self.touch.show(self.touching)
        if self.touching:
            fill_screen()
        else:
            self.capture_mouse()

    def _stop(self):
        self.playing = False
        self.keys.clear()
        self.trigger = self.trigger_pulled = self.aiming = False
        self.touch.reset()
        self.touch.show(False)
        self.touch.show_aiming(False)

    def pause(self):
        if self.playing:
            self._stop()
            if document.pointerLockElement:
                document.exitPointerLock()
            self.menu.show("Resume", f"Wave {self.world.wave or 1}, {self.world.score:,} points",
                           title="Paused", best=self.best, running=True)

    def game_over(self):
        self._stop()
        if document.pointerLockElement:
            document.exitPointerLock()
        w = self.world
        record = self.keep_score()
        plural = "zombie" if w.kills == 1 else "zombies"
        self.menu.show("Play again", f"Wave {w.wave}, {w.kills} {plural} put down, {w.score:,} points."
                       f"{' A new best!' if record else ''}", title="They got you", best=self.best)

    def keep_score(self):
        """Save a new best score. Returns whether it was one."""
        record = self.world.score > self.best and self.first_wave == 1
        if record:
            self.best = self.world.score
            save_number("best", self.best)
        return record

    def victory(self):
        self._stop()
        if document.pointerLockElement:
            document.exitPointerLock()
        record = self.keep_score()
        self.menu.show("Keep going", f"{self.beaten} is dead and the lights are back on. {self.world.score:,} points."
                       f"{' A new best!' if record else ''} Another boss waits on wave {self.world.wave + BOSS_EVERY}.",
                       title="You survived", best=self.best, running=True)

    # ---- frame ----------------------------------------------------------

    def resize(self):
        width, height = max(1, window.innerWidth), max(1, window.innerHeight)
        self.renderer.setSize(width, height, False)
        upright = degrees(2 * atan(tan(radians(NARROWEST_VIEW / 2)) * height / width))
        self.fov = self.camera.fov = min(WIDEST_VIEW, max(FIELD_OF_VIEW, upright))
        for camera in (self.camera, self.view_model.camera):
            camera.aspect = width / height
            camera.updateProjectionMatrix()
        self.title.resize(width / height)

    def controls(self):
        k, t = self.keys, self.touch
        c = Controls(
            forward=("KeyW" in k) - ("KeyS" in k) + t.forward,
            right=("KeyD" in k) - ("KeyA" in k) + t.right,
            sprint=bool(k & {"ShiftLeft", "ShiftRight"}) or t.sprint,
            jump="Space" in k or t.holding("jump"),
            aim=self.aiming,
            fire=self.trigger or t.holding("fire"),
            fire_pressed=t.take_pull() or self.trigger_pulled,
        )
        self.trigger_pulled = False
        return c

    def frame(self, now):
        window.requestAnimationFrame(self.frame_proxy)
        elapsed = 0 if self.last_time is None else max(0, (now - self.last_time) / 1000)
        dt = min(elapsed, 0.05)
        self.last_time = now
        if self.on_title:
            self.title.update(dt)
            self.effects.update(dt)
            self.show_lights(dt)
            self.flashlight.intensity = 0
            self.redraw_shadows()
            ear = self.title.camera.position
            self.listen(dt, (ear.x, ear.z), self.title.turn)
            self.renderer.clear()
            self.renderer.render(self.scene, self.title.camera)
            return
        if self.playing:
            self.turn_without_mouse(dt)
            if self.touching:
                self.assist_aim(dt)
            if self.quality:
                self.quality.frame(elapsed)
            self.redraw_shadows()
            self.world.step(dt, self.controls())
            self.handle_events()
            self.sync(dt)
            self.show_lights(dt)
            self.giant_effects.update(self.world.boss)
            self.groan(dt)
            self.presence.update(self.world, dt)
            self.effects.update(dt)
            self.hud.update(self.world, dt)
            if self.victory_timer > 0 and self.playing:
                self.victory_timer -= dt
                if self.victory_timer <= 0:
                    self.victory()
        p = self.world.player
        self.listen(dt, (p.pos[0], p.pos[2]), p.yaw, paused=not self.playing)
        self.place_camera(dt)
        self.renderer.clear()
        self.renderer.render(self.scene, self.camera)
        self.renderer.clearDepth()
        self.renderer.render(self.view_model.scene, self.view_model.camera)

    def zoom(self):
        return 1 + (self.world.weapon.spec.zoom - 1) * self.world.sights

    def listen(self, dt, ear, yaw, paused=False):
        w = self.world
        self.radio.update(dt, ear, yaw, self.lights.lot.time, w.power, w.boss.enemy.kind if w.boss else None, paused)

    def redraw_shadows(self):
        """Every other frame on phones. Elsewhere the renderer does it by itself."""
        if self.quality:
            self.renderer.shadowMap.needsUpdate = self.shadow_turn = not self.shadow_turn

    def place_camera(self, dt):
        fov = degrees(2 * atan(tan(radians(self.fov / 2)) / self.zoom()))
        if abs(fov - self.camera.fov) > 0.01:
            self.camera.fov = fov
            self.camera.updateProjectionMatrix()
        p = self.world.player
        self.camera.position.set(p.pos[0], p.pos[1] + EYE_HEIGHT, p.pos[2])
        self.camera.rotation.set(min(p.pitch + p.recoil, 1.55), p.yaw, 0)
        x, y, z = p.eye
        dx, dy, dz = p.aim()
        self.flashlight.position.set(x, y - 0.15, z)
        self.flashlight.target.position.set(x + dx * 10, y + dy * 10, z + dz * 10)
        if self.playing:
            w = self.world
            reloading = 1 - w.reload_timer / w.weapon.spec.reload if w.reload_timer > 0 else None
            for step in self.view_model.update(dt, hypot(p.vel[0], p.vel[2]), p.grounded, reloading, w.sights):
                self.audio.reload_step(step)
            self.muzzle_light.intensity = 60 if self.view_model.flash_time > 0 else 0

    def groan(self, dt):
        """Every so often, one of the nearer zombies moans."""
        self.groan_timer -= dt
        if self.groan_timer > 0 or not self.world.enemies:
            return
        x, _, z = self.world.player.pos
        near = sorted((hypot(e.pos[0] - x, e.pos[2] - z), e.kind)
                      for e in self.world.enemies if e.kind != "usher")[:4]  # He whispers instead
        if not near:
            return
        distance, kind = random.choice(near)
        self.audio.groan(max(0, 1 - distance / 25), deep=kind in ("brute", "projectionist"))
        self.groan_timer = random.uniform(0.7, 2.6)

    def sync(self, dt):
        """Create, move and remove meshes to match the simulation."""
        w = self.world
        alive = set()
        for enemy in w.enemies:
            alive.add(enemy.id)
            if enemy.id not in self.views:
                self.views[enemy.id] = view = self.models.enemy(enemy.kind)
                self.scene.add(view.root)
                if w.boss and enemy is w.boss.enemy:
                    view.boss = w.boss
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
        self.radio.shot_at([end for end, hit_enemy in impacts if not hit_enemy])
        self.view_model.fired()
        p = self.world.player
        x, y, z = p.eye
        dx, dy, dz = p.aim()
        hip = 1 - self.world.sights
        rx, rz = cos(p.yaw) * 0.22 * hip, -sin(p.yaw) * 0.22 * hip
        muzzle = (x + dx * 0.9 + rx, y + dy * 0.9 - 0.05 - 0.11 * hip, z + dz * 0.9 + rz)
        self.muzzle_light.position.set(*muzzle)
        few = len(impacts) > 1
        for end, hit_enemy in impacts:
            self.effects.tracer(muzzle, end)
            if hit_enemy:
                self.effects.burst(end, BLOOD, 3 if few else 8, 2.5)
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
        if points:  # Helpers that drop with their boss are worth nothing
            self.hud.feed(f"+{points} {kind.capitalize()}{' headshot' if head and kind not in BOSS_HINTS else ''}")

    def on_spawn(self, pos):
        self.effects.burst((pos[0], 0.2, pos[2]), DUST, 22, 4)

    def on_melee(self, enemy_id):
        if enemy_id in self.views:
            self.views[enemy_id].attack()
            self.audio.groan(0.8)

    def on_enemy_shot(self, _id, distance, muzzle):
        self.effects.burst(muzzle, ACID, 5, 1.5)
        if distance < 22:
            self.audio.enemy_shot()

    def on_bolt_hit(self, pos):
        self.effects.burst(pos, ACID, 9, 2.5)

    def on_hurt(self, angle):
        self.audio.hurt()
        self.hud.hurt(angle)

    def on_game_over(self):
        self.game_over()

    def on_select(self, weapon):
        self.view_model.show(weapon)
        self.hud.show_guns(self.world)

    def on_reload(self):
        gun = self.world.weapon
        need = gun.spec.magazine - gun.ammo
        self.view_model.reload(need if gun.reserve is None else min(need, gun.reserve), gun.ammo == 0)

    def on_reloaded(self):
        pass  # The view model has already shown it and made its sounds

    def on_empty(self):
        self.audio.empty()

    def on_pickup(self, kind):
        self.audio.pickup()
        self.hud.feed("+25 health" if kind == "health" else "+ Ammo")

    def on_wave(self, number):
        self.audio.wave()
        self.hud.banner(f"Wave {number}")

    def on_boss(self, name):
        self.audio.boss()
        self.hud.banner(name, 3)
        self.hud.feed(BOSS_HINTS[self.world.boss.enemy.kind], 6)

    def on_lamp_broken(self, index):
        x, z, turn = arena.LAMPS[index]
        self.audio.lamp_broken()
        self.effects.burst((x + sin(turn) * 0.4, 4.1, z + cos(turn) * 0.4), SPARKS, 26, 5)

    def on_blackout(self):
        self.audio.power_cut()
        self.audio.screech()
        self.hud.banner("Lights out", 2.5)

    def on_flicker(self, _lit):
        self.audio.flicker()

    def on_screech(self):
        self.audio.screech()

    def on_boss_sweep(self):
        self.audio.swipe()

    def on_boss_slam(self):
        self.audio.windup()

    def on_boss_charge(self):
        self.audio.beam_charge(BEAM_CHARGE)

    def on_beam(self):
        self.audio.beam(BEAM_TIME)

    def on_slam(self, pos):
        self.audio.slam()
        self.effects.burst(pos, DUST, 40, 7)

    def on_arm_lost(self, name, pos):
        self.audio.arm_lost()
        self.effects.burst(pos, BLOOD, 45, 5)
        self.hud.feed("The blades are off" if name == "blade" else "The fist is off. Take cover from the beam", 3)

    def on_victory(self, name):
        self.audio.victory()
        self.beaten = name
        self.hud.banner(f"{name} is dead", 3)
        self.victory_timer = VICTORY_DELAY

    def on_wave_clear(self, number):
        if self.victory_timer > 0:  # The boss has his own message
            return
        self.audio.pickup()
        self.hud.banner(f"Wave {number} cleared", 2.5)
