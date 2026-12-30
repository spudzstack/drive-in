"""The whole game, minus the browser.

`World.step()` advances the game. Anything the front end should show or play is
appended to `World.events` as a tuple whose first item is the event name.
"""

import random
from dataclasses import dataclass, field
from itertools import count
from math import atan2, cos, exp, hypot, inf, pi, sin

from . import arena, config as cfg
from .navigation import FlowField
from .physics import (
    can_see, direction_to, make_box, move_body, ray_box, ray_sphere, ray_world, resolve_circle,
)
from .projectionist import Projectionist
from .usher import Usher

BOSSES = {"usher": Usher, "projectionist": Projectionist}
MAX_PITCH = pi / 2 - 0.02


@dataclass
class Controls:
    forward: float = 0  # -1 to 1
    right: float = 0  # -1 to 1
    sprint: bool = False
    jump: bool = False
    aim: bool = False  # aiming down sights
    fire: bool = False  # trigger held
    fire_pressed: bool = False  # trigger pulled since the last step


@dataclass
class Weapon:
    id: str
    ammo: int
    reserve: int | None

    @property
    def spec(self):
        return cfg.WEAPONS[self.id]


@dataclass
class Enemy:
    id: int
    kind: str
    pos: list
    health: float
    cooldown: float
    yaw: float = 0
    moving: bool = False
    burst_left: int = 0
    strafe: int = 1
    sees_player: bool = False
    look_timer: float = 0
    rising: float = cfg.RISE_TIME
    windup: float = 0  # above 0 while a claw attack is on its way
    pace: float = 1
    lit: bool = False  # caught in the flashlight (only the Usher minds)

    @property
    def spec(self):
        return cfg.ENEMIES[self.kind]

    @property
    def head(self):
        return (self.pos[0], self.pos[1] + 1.6 * self.spec.scale, self.pos[2])


@dataclass
class Bolt:
    id: int
    pos: list
    direction: tuple
    damage: float
    life: float = 4


@dataclass
class Pickup:
    id: int
    kind: str  # "health" or "ammo"
    pos: list
    life: float = cfg.PICKUP_LIFETIME


@dataclass
class Player:
    pos: list
    vel: list = field(default_factory=lambda: [0, 0, 0])
    yaw: float = 0
    pitch: float = 0
    recoil: float = 0
    health: float = cfg.PLAYER_HEALTH
    grounded: bool = True

    @property
    def eye(self):
        return (self.pos[0], self.pos[1] + cfg.EYE_HEIGHT, self.pos[2])

    @property
    def chest(self):
        return (self.pos[0], self.pos[1] + 1.1, self.pos[2])

    def turn(self, d_yaw, d_pitch):
        self.yaw += d_yaw
        self.pitch = max(-MAX_PITCH, min(MAX_PITCH, self.pitch + d_pitch))

    def aim(self):
        pitch = min(MAX_PITCH, self.pitch + self.recoil)
        return (-sin(self.yaw) * cos(pitch), sin(pitch), -cos(self.yaw) * cos(pitch))


class World:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.ids = count(1)
        self.events = []
        self.boxes = arena.COLLIDERS
        self.nav = FlowField(arena.HALF, self.boxes)
        x, z = arena.PLAYER_START
        self.player = Player([x, 0, z])
        self.weapons = [Weapon(k, s.magazine, s.reserve) for k, s in cfg.WEAPONS.items()]
        self.burst_left = 0  # Shots still to come from the last pull of the trigger
        self.current = 0
        self.fire_timer = 0
        self.reload_timer = 0
        self.sights = 0  # 0 at the hip, 1 fully aimed
        self.enemies = []
        self.bolts = []
        self.pickups = []
        self.wave = 0
        self.queue = []
        self.spawn_timer = 0
        self.break_timer = 2.0
        self.score = 0
        self.kills = 0
        self.over = False
        self.boss = None
        self.lamps = [True] * len(arena.LAMPS)
        self.power = True  # Neon and the movie
        self.flashlight = True

    @property
    def weapon(self):
        return self.weapons[self.current]

    @property
    def remaining(self):
        return len(self.enemies) + len(self.queue)

    def emit(self, *event):
        self.events.append(event)

    # ---- one tick -------------------------------------------------------

    def step(self, dt, controls):
        if self.over:
            return
        self._update_sights(dt, controls)
        self._move_player(dt, controls)
        self._update_weapon(dt, controls)
        self._update_waves(dt)
        self.nav.update(self.player.pos[0], self.player.pos[2])
        for enemy in list(self.enemies):  # The boss can add helpers on the way
            self._update_enemy(enemy, dt)
        self._separate_enemies()
        self._update_bolts(dt)
        self._update_pickups(dt)

    # ---- player ---------------------------------------------------------

    def _update_sights(self, dt, c):
        change = dt / cfg.AIM_TIME
        if c.aim and self.reload_timer <= 0:
            self.sights = min(1, self.sights + change)
        else:
            self.sights = max(0, self.sights - change)

    def _move_player(self, dt, c):
        p = self.player
        length = max(1, hypot(c.forward, c.right))
        sprinting = c.sprint and c.forward > 0 and not c.fire and not c.aim
        speed = (cfg.SPRINT_SPEED if sprinting else cfg.WALK_SPEED) / length
        speed *= 1 - (1 - cfg.AIM_SPEED) * self.sights
        s, k = sin(p.yaw), cos(p.yaw)
        target_x = (-s * c.forward + k * c.right) * speed
        target_z = (-k * c.forward - s * c.right) * speed
        blend = 1 - exp(-(14 if p.grounded else 4) * dt)
        p.vel[0] += (target_x - p.vel[0]) * blend
        p.vel[2] += (target_z - p.vel[2]) * blend
        if c.jump and p.grounded:
            p.vel[1] = cfg.JUMP_SPEED
        p.vel[1] -= cfg.GRAVITY * dt
        p.grounded = move_body(p.pos, p.vel, cfg.PLAYER_RADIUS, cfg.PLAYER_HEIGHT, self.boxes, dt)
        p.recoil *= exp(-9 * dt)

    def damage_player(self, amount, source):
        if self.over:
            return
        p = self.player
        p.health = max(0, p.health - amount)
        # Angle to the attacker, clockwise from straight ahead.
        dx, dz = source[0] - p.pos[0], source[2] - p.pos[2]
        forward = -sin(p.yaw) * dx - cos(p.yaw) * dz
        right = cos(p.yaw) * dx - sin(p.yaw) * dz
        self.emit("hurt", atan2(right, forward))
        if p.health <= 0:
            self.over = True
            self.emit("game_over")

    # ---- weapons --------------------------------------------------------

    def select(self, index):
        if 0 <= index < len(self.weapons) and index != self.current:
            self.current = index
            self.reload_timer = 0
            self.burst_left = 0
            self.sights = 0
            self.fire_timer = 0.25
            self.emit("select", self.weapon.id)

    def reload(self):
        w = self.weapon
        if self.reload_timer > 0 or w.ammo >= w.spec.magazine or w.reserve == 0:
            return
        self.reload_timer = w.spec.reload
        self.burst_left = 0
        self.emit("reload")

    def spread(self):
        moving = hypot(self.player.vel[0], self.player.vel[2]) / cfg.WALK_SPEED
        factor = 1 + 0.8 * min(moving, 1.5) + (0 if self.player.grounded else 1.5)
        steadier = 1 - (1 - self.weapon.spec.aimed_spread) * self.sights
        return (self.weapon.spec.spread * factor + self.player.recoil * 0.25) * steadier

    def _update_weapon(self, dt, c):
        w = self.weapon
        self.fire_timer = max(0, self.fire_timer - dt)
        if self.reload_timer > 0:
            self.reload_timer -= dt
            if self.reload_timer <= 0:
                need = w.spec.magazine - w.ammo
                taken = need if w.reserve is None else min(need, w.reserve)
                w.ammo += taken
                if w.reserve is not None:
                    w.reserve -= taken
                self.emit("reloaded")
            return
        wants_fire = c.fire if w.spec.automatic else c.fire_pressed
        if not (wants_fire or c.fire_pressed or self.burst_left) or self.fire_timer > 0:
            return
        if w.ammo > 0:
            self._fire(w)
            if w.spec.burst > 1:
                self.burst_left = (self.burst_left or w.spec.burst) - 1
                if self.burst_left == 0:
                    self.fire_timer = w.spec.burst_rest
            if w.ammo == 0:
                self.burst_left = 0
                self.reload()
        elif w.reserve == 0:
            if c.fire_pressed:
                self.emit("empty")
        else:
            self.reload()

    def _fire(self, w):
        spec = w.spec
        w.ammo -= 1
        self.fire_timer = spec.interval
        aim, eye, spread = self.player.aim(), self.player.eye, self.spread()
        impacts = []
        totals = {}  # (enemy id, part) -> [enemy, damage, part]
        for _ in range(spec.pellets):
            d = self._scatter(aim, spread)
            wall = ray_world(eye, d, self.boxes)
            enemy, dist, part = self._hit_enemy(eye, d, wall)
            end = tuple(eye[i] + d[i] * min(dist, 200) for i in range(3))
            impacts.append((end, enemy is not None))
            if enemy:
                entry = totals.setdefault((enemy.id, part), [enemy, 0, part])
                entry[1] += spec.damage
        self.player.recoil += spec.kick * (1 - 0.3 * self.sights)
        self.emit("shot", w.id, impacts)
        for enemy, damage, part in totals.values():
            if enemy.health <= 0:
                continue
            if self.boss and enemy is self.boss.enemy:
                damage = self.boss.damage(part, damage)
            elif part == "head":
                damage *= cfg.HEADSHOT
            self._damage_enemy(enemy, damage, part in ("head", "lamp"))

    def _scatter(self, d, spread):
        # Offset within a disc perpendicular to the aim direction.
        angle = self.rng.random() * 2 * pi
        r = spread * self.rng.random() ** 0.5
        flat = hypot(d[0], d[2]) or 1e-9
        rx, rz = -d[2] / flat, d[0] / flat
        ux, uy, uz = -rz * d[1], rz * d[0] - rx * d[2], rx * d[1]
        a, b = cos(angle) * r, sin(angle) * r
        v = (d[0] + rx * a + ux * b, d[1] + uy * b, d[2] + rz * a + uz * b)
        length = hypot(*v)
        return (v[0] / length, v[1] / length, v[2] / length)

    def _hit_enemy(self, origin, d, limit):
        """Nearest enemy along a ray: (enemy or None, distance, part that was hit)."""
        best = (None, limit, "")
        for e in self.enemies:
            if self.boss and e is self.boss.enemy:
                found = self.boss.hit(origin, d)
                if found:
                    if found[0] < best[1]:
                        best = (e, *found)
                    continue
            s = e.spec.scale
            head = ray_sphere(origin, d, e.head, 0.2 * s)
            body = ray_box(origin, d, make_box(e.pos[0], e.pos[2], 0.62 * s, 0.62 * s, 1.4 * s))
            dist = min(head, body)
            if dist < best[1]:
                best = (e, dist, "head" if head < inf and head <= body + 0.3 else "")
        return best

    def _damage_enemy(self, enemy, amount, head):
        enemy.health -= amount
        killed = enemy.health <= 0
        self.emit("hit", enemy.id, head, killed)
        if not killed:
            return
        self.enemies.remove(enemy)
        self.kills += 1
        points = int(enemy.spec.score * (1.5 if head else 1))
        self.score += points
        self.emit("killed", enemy.id, enemy.kind, tuple(enemy.pos), points, head)
        if self.boss and enemy is self.boss.enemy:
            self._beat_boss(enemy)
            return
        roll = self.rng.random()
        if enemy.kind == "brute" or roll < 0.32:
            self._drop("ammo", enemy.pos)
        elif roll < 0.5:
            self._drop("health", enemy.pos)

    def _beat_boss(self, boss):
        """The dead drop with him, and the lights come back on."""
        for other in self.enemies:
            self.emit("killed", other.id, other.kind, tuple(other.pos), 0, False)
        self.enemies, self.bolts, self.boss = [], [], None
        self.lamps = [True] * len(self.lamps)
        self.power = self.flashlight = True
        self._drop("health", boss.pos)
        self.emit("victory", boss.spec.name)

    # ---- pickups --------------------------------------------------------

    def _drop(self, kind, pos):
        self.pickups.append(Pickup(next(self.ids), kind, [pos[0], 0, pos[2]]))

    def _update_pickups(self, dt):
        p = self.player
        kept = []
        for item in self.pickups:
            item.life -= dt
            near = hypot(item.pos[0] - p.pos[0], item.pos[2] - p.pos[2]) < 1.2 and p.pos[1] < 1.3
            if near and self._collect(item):
                continue
            if item.life > 0:
                kept.append(item)
        self.pickups = kept

    def _collect(self, item):
        if item.kind == "health":
            if self.player.health >= cfg.PLAYER_HEALTH:
                return False
            self.player.health = min(cfg.PLAYER_HEALTH, self.player.health + 25)
        else:
            self._add_ammo()
        self.emit("pickup", item.kind)
        return True

    def _add_ammo(self):
        for w in self.weapons:
            if w.reserve is not None:
                w.reserve = min(w.spec.reserve * 2, w.reserve + w.spec.ammo_drop)

    # ---- waves ----------------------------------------------------------

    def _update_waves(self, dt):
        if self.break_timer > 0:
            self.break_timer -= dt
            if self.break_timer <= 0:
                self.wave += 1
                self.spawn_timer = 0
                if self.wave % cfg.BOSS_EVERY == 0:
                    self._start_boss()
                    return
                self.queue = cfg.wave_roster(self.wave)
                self.rng.shuffle(self.queue)
                self.emit("wave", self.wave)
            return
        if not self.remaining:
            self.break_timer = cfg.WAVE_BREAK
            self.score += 100 * self.wave
            self._add_ammo()
            self.emit("wave_clear", self.wave)
            return
        self.spawn_timer -= dt
        if self.queue and self.spawn_timer <= 0 and len(self.enemies) < cfg.MAX_ALIVE:
            self.spawn_timer = max(0.35, 1.1 - self.wave * 0.07)
            self.spawn(self.queue.pop())

    def _start_boss(self):
        for w in self.weapons:  # A fair fight starts with full pockets
            w.ammo = w.spec.magazine
            if w.reserve is not None:
                w.reserve = max(w.reserve, w.spec.reserve)
        turn = self.wave // cfg.BOSS_EVERY - 1
        kind = cfg.BOSSES[turn % len(cfg.BOSSES)]
        enemy = self.spawn(kind, BOSSES[kind].ENTRANCE)
        returns = turn // len(cfg.BOSSES)
        enemy.health *= 1 + cfg.BOSS_GROWTH * returns if returns else cfg.BOSS_DEBUT.get(kind, 1)
        self.boss = BOSSES[kind](self, enemy)
        self.emit("boss", enemy.spec.name)

    def spawn(self, kind, at=None):
        if at is None:
            px, _, pz = self.player.pos
            far = [s for s in arena.SPAWNS if hypot(s[0] - px, s[1] - pz) > 15]
            x, z = self.rng.choice(far)
            at = (x + self.rng.uniform(-1, 1), z + self.rng.uniform(-1, 1))
        spec = cfg.ENEMIES[kind]
        enemy = Enemy(
            next(self.ids), kind, [at[0], 0, at[1]], spec.health,
            cooldown=self.rng.uniform(0.6, 1.4), strafe=self.rng.choice((-1, 1)),
            look_timer=self.rng.random() * 0.2, pace=self.rng.uniform(0.85, 1.15),
        )
        self.enemies.append(enemy)
        self.emit("spawn", tuple(enemy.pos))
        return enemy

    # ---- enemies --------------------------------------------------------

    def _update_enemy(self, e, dt):
        spec, p = e.spec, self.player
        dx, dz = p.pos[0] - e.pos[0], p.pos[2] - e.pos[2]
        dist = hypot(dx, dz) or 1e-9
        if e.rising > 0:
            e.rising -= dt
            e.yaw = atan2(dx, dz)
            return
        if self.boss and e is self.boss.enemy:
            self.boss.update(dt)
            return

        e.look_timer -= dt
        if e.look_timer <= 0:  # Sight checks are the costly part, so stagger them.
            e.look_timer = 0.2
            e.sees_player = can_see(e.head, p.chest, self.boxes)

        move = None
        if spec.ranged and e.sees_player and dist < spec.attack_range * 0.7:
            # In a good firing position: circle, and back off when crowded.
            back = -0.8 if dist < 6 else 0
            move = (-dz / dist * e.strafe + dx / dist * back, dx / dist * e.strafe + dz / dist * back)
            if self.rng.random() < dt * 0.5:
                e.strafe = -e.strafe
            speed = spec.speed * 0.6
        elif not spec.ranged and dist < 1.2:
            speed = 0
        else:
            speed = spec.speed
            if e.sees_player and dist < 3:
                move = (dx / dist, dz / dist)
            else:
                move = self.nav.direction(e.pos[0], e.pos[2]) or (dx / dist, dz / dist)

        e.moving = move is not None
        if move:
            speed *= e.pace * (0.4 if e.windup > 0 else 1)
            e.pos[0] += move[0] * speed * dt
            e.pos[2] += move[1] * speed * dt
        facing = (dx, dz) if e.sees_player or not move else move
        turn = (atan2(facing[0], facing[1]) - e.yaw + pi) % (2 * pi) - pi
        e.yaw += turn * (1 - exp(-10 * dt))

        e.cooldown -= dt
        if e.windup > 0:
            e.windup -= dt
            if e.windup <= 0 and dist < spec.attack_range + 0.3 and p.pos[1] < 1.6:
                self.damage_player(spec.damage, e.pos)
            return
        if e.cooldown > 0 or not e.sees_player or dist > spec.attack_range:
            return
        if not spec.ranged:
            if p.pos[1] < 1.6:
                e.cooldown = spec.attack_interval
                e.windup = cfg.WINDUP_TIME
                self.emit("melee", e.id)
            return
        if e.burst_left <= 0:
            e.burst_left = spec.burst
        e.burst_left -= 1
        e.cooldown = 0.16 if e.burst_left else spec.attack_interval * self.rng.uniform(0.8, 1.2)
        self._shoot_bolt(e)

    def _shoot_bolt(self, e):
        s = e.spec.scale
        fx, fz = sin(e.yaw), cos(e.yaw)
        origin = [e.pos[0] + fx * 0.4 * s, 1.5 * s, e.pos[2] + fz * 0.5 * s]
        d, dist = direction_to(origin, self.player.chest)
        # Aim is loose on purpose: moving players should be able to dodge.
        d = self._scatter(d, 0.05)
        self.bolts.append(Bolt(next(self.ids), origin, d, e.spec.damage))
        self.emit("enemy_shot", e.id, dist, tuple(origin))

    def _separate_enemies(self):
        for i, a in enumerate(self.enemies):
            for b in self.enemies[i + 1:]:
                dx, dz = b.pos[0] - a.pos[0], b.pos[2] - a.pos[2]
                gap = a.spec.radius + b.spec.radius
                if abs(dx) >= gap or abs(dz) >= gap:
                    continue
                dist = hypot(dx, dz)
                if dist < gap:
                    ux, uz = (dx / dist, dz / dist) if dist > 1e-6 else (1, 0)
                    push = (gap - dist) / 2
                    a.pos[0] -= ux * push
                    a.pos[2] -= uz * push
                    b.pos[0] += ux * push
                    b.pos[2] += uz * push
        for e in self.enemies:
            before = (e.pos[0], e.pos[2])
            resolve_circle(e.pos, e.spec.radius, self.boxes)
            if hypot(e.pos[0] - before[0], e.pos[2] - before[1]) > 0.02:
                e.strafe = -e.strafe

    def _update_bolts(self, dt):
        p = self.player
        r, h = cfg.PLAYER_RADIUS + 0.08, cfg.PLAYER_HEIGHT
        x, y, z = p.pos
        target = type(self.boxes[0])(x - r, y, z - r, x + r, y + h, z + r)
        alive = []
        for b in self.bolts:
            travel = cfg.BOLT_SPEED * dt
            wall = ray_world(b.pos, b.direction, self.boxes)
            player = ray_box(b.pos, b.direction, target)
            if player <= travel and player <= wall:
                source = [b.pos[i] - b.direction[i] * 5 for i in range(3)]
                self.damage_player(b.damage, source)
                continue
            if wall <= travel:
                self.emit("bolt_hit", tuple(b.pos[i] + b.direction[i] * wall for i in range(3)))
                continue
            for i in range(3):
                b.pos[i] += b.direction[i] * travel
            b.life -= dt
            if b.life > 0:
                alive.append(b)
        self.bolts = alive
