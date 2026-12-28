"""The Usher: a boss who puts out the lamps, hides in the dark and rushes the player.

He loops through four states:

    snuff  run to a lamp and break it
    hunt   rush the player and slash; the flashlight slows him down
    flee   sprint to a hiding place, once he has struck or cannot bear the light
    stalk  wait there briefly, then hunt again or go for another lamp

Below BLACKOUT_AT health he cuts the power, and the flashlight starts to fail.
"""

from copy import copy
from math import atan2, cos, exp, hypot, pi, sin

from . import arena, config as cfg
from .physics import can_see, direction_to


class Usher:
    def __init__(self, world, enemy):
        self.world = world
        self.enemy = enemy
        self.max_health = enemy.health
        self.nav = copy(world.nav)  # Shares the map but follows its own goal
        self.rng = world.rng
        self.state = "snuff"
        self.timer = 0
        self.goal = None
        self.lamp = None
        self.dazzle = 0  # Seconds of flashlight he has endured
        self.summon_timer = cfg.USHER_SUMMON_TIME
        self.flicker_timer = 6

    @property
    def share(self):
        return max(0, self.enemy.health / self.max_health)

    def enter(self, state):
        self.state = state
        self.timer = 0
        self.goal = None

    # ---- one tick -------------------------------------------------------

    def update(self, dt):
        e, w = self.enemy, self.world
        self.timer += dt
        e.look_timer -= dt
        if e.look_timer <= 0:
            e.look_timer = 0.1
            e.sees_player = can_see(e.head, w.player.eye, w.boxes)
        e.lit = self._in_the_light()
        self.dazzle = self.dazzle + dt if e.lit else max(0, self.dazzle - dt * 0.6)
        if w.power and self.share < cfg.USHER_BLACKOUT_AT:
            w.power = False
            w.emit("blackout")
            self.enter("flee")
        self._flicker(dt)
        self._summon(dt)
        e.cooldown -= dt
        if e.windup > 0:
            self._strike(dt)
        else:
            getattr(self, f"_{self.state}")(dt)

    def _in_the_light(self):
        e, p = self.enemy, self.world.player
        if not (self.world.flashlight and e.sees_player):
            return False
        chest = (e.pos[0], 1.2 * e.spec.scale, e.pos[2])
        d, dist = direction_to(p.eye, chest)
        return dist < cfg.FLASHLIGHT_RANGE and sum(a * b for a, b in zip(d, p.aim())) > cos(cfg.FLASHLIGHT_ANGLE)

    def _flicker(self, dt):
        w = self.world
        if w.power:
            return
        self.flicker_timer -= dt
        if self.flicker_timer <= 0:
            w.flashlight = not w.flashlight
            self.flicker_timer = self.rng.uniform(4.5, 7.5) if w.flashlight else self.rng.uniform(0.6, 1.1)
            w.emit("flicker", w.flashlight)

    def _summon(self, dt):
        w = self.world
        self.summon_timer -= dt
        if self.summon_timer > 0:
            return
        self.summon_timer = cfg.USHER_SUMMON_TIME
        for kind in ("walker", "walker") if w.power else ("walker", "runner"):
            if len(w.enemies) < cfg.USHER_MAX_HELPERS + 1:
                w.spawn(kind)

    # ---- states ---------------------------------------------------------

    def _snuff(self, dt):
        lit = [i for i, on in enumerate(self.world.lamps) if on]
        if not lit:
            self.enter("hunt")
            return
        if self.goal is None:
            x, _, z = self.enemy.pos
            self.lamp = min(lit, key=lambda i: hypot(arena.LAMPS[i][0] - x, arena.LAMPS[i][1] - z))
            lx, lz, turn = arena.LAMPS[self.lamp]
            self.goal = (lx + sin(turn) * 1.6, lz + cos(turn) * 1.6)
            self.timer = 0
        if self._walk(self.goal, cfg.USHER_FLEE_SPEED * 0.8, dt) > 1.2 and self.timer < 8:
            return
        self.world.lamps[self.lamp] = False
        self.world.emit("lamp_broken", self.lamp)
        # He opens by breaking two lamps, then takes one between attacks
        self.enter("snuff" if len(lit) > 3 else "hunt")

    def _hunt(self, dt):
        e, p = self.enemy, self.world.player
        speed = e.spec.speed * (cfg.USHER_LIT_SPEED if e.lit else 1)
        dist = self._walk((p.pos[0], p.pos[2]), speed, dt, stop=1.5)
        if dist < e.spec.attack_range and e.cooldown <= 0 and e.sees_player and p.pos[1] < 1.6:
            e.cooldown = e.spec.attack_interval
            e.windup = cfg.USHER_WINDUP
            self.world.emit("melee", e.id)
        elif self.dazzle > cfg.USHER_DAZZLE_TIME or self.timer > 8:
            self.world.emit("screech")
            self.enter("flee")

    def _strike(self, dt):
        e, w = self.enemy, self.world
        e.moving = False
        e.windup -= dt
        if e.windup > 0:
            return
        dist = hypot(w.player.pos[0] - e.pos[0], w.player.pos[2] - e.pos[2])
        if dist < e.spec.attack_range + 0.3 and w.player.pos[1] < 1.6:
            w.damage_player(e.spec.damage, e.pos)
            self.enter("flee")

    def _flee(self, dt):
        if self.goal is None:
            self.goal = self._hiding_place()
        if self._walk(self.goal, cfg.USHER_FLEE_SPEED, dt) < 0.8 or self.timer > 5:
            self.dazzle = 0
            self.enter("stalk")

    def _stalk(self, dt):
        self._face_player(dt)
        self.enemy.moving = False
        patience = 1.6 if self.world.power else 0.8
        if self.enemy.lit and self.timer > 0.5:  # Found him: he attacks at once
            self.enter("hunt")
        elif self.timer > patience:
            self.enter("snuff" if any(self.world.lamps) and self.rng.random() < 0.6 else "hunt")

    # ---- movement -------------------------------------------------------

    def _hiding_place(self):
        """A spot out of the player's sight, or at least behind their back."""
        w, p = self.world, self.world.player
        best, best_score = None, 0
        for _ in range(60):
            angle, r = self.rng.uniform(0, 2 * pi), self.rng.uniform(9, 17)
            x, z = p.pos[0] + sin(angle) * r, p.pos[2] + cos(angle) * r
            if max(abs(x), abs(z)) > arena.HALF - 1.5 or not w.nav.free[w.nav.cell(x, z)]:
                continue
            ahead = (-sin(p.yaw) * (x - p.pos[0]) - cos(p.yaw) * (z - p.pos[2])) / r
            score = ahead * 3 + (6 if can_see(p.eye, (x, 1.8, z), w.boxes) else 0)
            if best is None or score < best_score:
                best, best_score = (x, z), score
        return best or (0, 0)

    def _walk(self, goal, speed, dt, stop=0.0):
        """Take a step towards a goal. Returns the distance that was left."""
        e = self.enemy
        dx, dz = goal[0] - e.pos[0], goal[1] - e.pos[2]
        dist = hypot(dx, dz) or 1e-9
        e.moving = dist > stop
        if not e.moving:
            self._face_player(dt)
            return dist
        self.nav.update(*goal)
        way = (self.nav.direction(e.pos[0], e.pos[2]) if dist > 1.5 else None) or (dx / dist, dz / dist)
        step = min(speed * dt, dist)
        e.pos[0] += way[0] * step
        e.pos[2] += way[1] * step
        self._turn(way, dt)
        return dist

    def _face_player(self, dt):
        e, p = self.enemy, self.world.player
        self._turn((p.pos[0] - e.pos[0], p.pos[2] - e.pos[2]), dt)

    def _turn(self, way, dt):
        e = self.enemy
        turn = (atan2(way[0], way[1]) - e.yaw + pi) % (2 * pi) - pi
        e.yaw += turn * (1 - exp(-12 * dt))
