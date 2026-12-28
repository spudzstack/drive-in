"""The Usher: a boss who puts out the lamps, hides in the dark and rushes the player.

He loops through four states:

    snuff  run to a lamp and break it
    hunt   rush the player and slash; the flashlight slows him down
    flee   sprint to a hiding place, once he has struck or cannot bear the light
    stalk  wait there briefly, then hunt again or go for another lamp

Below BLACKOUT_AT health he cuts the power, and the flashlight starts to fail.
"""

from math import cos, hypot, pi, sin

from . import arena, config as cfg
from .boss import Boss
from .physics import can_see, direction_to


class Usher(Boss):
    def __init__(self, world, enemy):
        super().__init__(world, enemy)
        self.enter("snuff")
        self.lamp = None
        self.dazzle = 0  # Seconds of flashlight he has endured
        self.summon_timer = cfg.USHER_SUMMON_TIME
        self.flicker_timer = 6

    def enter(self, state):
        super().enter(state)
        self.goal = None

    # ---- one tick -------------------------------------------------------

    def update(self, dt):
        e, w = self.enemy, self.world
        self.timer += dt
        self.look(dt)
        e.lit = self._in_the_light()
        self.dazzle = self.dazzle + dt if e.lit else max(0, self.dazzle - dt * 0.6)
        if w.power and self.share < cfg.USHER_BLACKOUT_AT:
            w.power = False
            w.emit("blackout")
            self.enter("flee")
        self._flicker(dt)
        self.summon(dt, ("walker", "walker") if w.power else ("walker", "runner"),
                    cfg.USHER_SUMMON_TIME, cfg.USHER_MAX_HELPERS)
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
        if self.walk(self.goal, cfg.USHER_FLEE_SPEED * 0.8, dt) > 1.2 and self.timer < 8:
            return
        self.world.lamps[self.lamp] = False
        self.world.emit("lamp_broken", self.lamp)
        # He opens by breaking two lamps, then takes one between attacks
        self.enter("snuff" if len(lit) > 3 else "hunt")

    def _hunt(self, dt):
        e, p = self.enemy, self.world.player
        speed = e.spec.speed * (cfg.USHER_LIT_SPEED if e.lit else 1)
        dist = self.walk((p.pos[0], p.pos[2]), speed, dt, stop=1.5)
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
        if self.distance() < e.spec.attack_range + 0.3 and w.player.pos[1] < 1.6:
            w.damage_player(e.spec.damage, e.pos)
            self.enter("flee")

    def _flee(self, dt):
        if self.goal is None:
            self.goal = self._hiding_place()
        if self.walk(self.goal, cfg.USHER_FLEE_SPEED, dt) < 0.8 or self.timer > 5:
            self.dazzle = 0
            self.enter("stalk")

    def _stalk(self, dt):
        self.face_player(dt)
        self.enemy.moving = False
        patience = 1.6 if self.world.power else 0.8
        if self.enemy.lit and self.timer > 0.5:  # Found him: he attacks at once
            self.enter("hunt")
        elif self.timer > patience:
            self.enter("snuff" if any(self.world.lamps) and self.rng.random() < 0.6 else "hunt")

    # ---- hiding ---------------------------------------------------------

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
