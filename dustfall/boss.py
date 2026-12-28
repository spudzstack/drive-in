"""What every boss shares: states, sight, movement and calling for help."""

from copy import copy
from math import atan2, exp, hypot, pi

from . import config as cfg
from .physics import can_see


class Boss:
    ENTRANCE = None  # Where he arrives; None picks a spawn point
    exposed = False  # True while his weak spot is open

    def __init__(self, world, enemy):
        self.world = world
        self.enemy = enemy
        self.max_health = enemy.health
        self.nav = copy(world.nav)  # Shares the map but follows its own goal
        self.rng = world.rng
        self.timer = 0
        self.summon_timer = 0

    @property
    def share(self):
        return max(0, self.enemy.health / self.max_health)

    def enter(self, state):
        self.state = state
        self.timer = 0

    def hit(self, origin, d):
        """Distance to him along a ray and the part it strikes, or None for the usual body and head."""
        return None

    def damage(self, part, amount):
        """The damage that a hit on a part really does."""
        return amount * (cfg.HEADSHOT if part == "head" else 1)

    def look(self, dt):
        e, w = self.enemy, self.world
        e.look_timer -= dt
        if e.look_timer <= 0:
            e.look_timer = 0.1
            e.sees_player = can_see(e.head, w.player.eye, w.boxes)

    def summon(self, dt, kinds, interval, most):
        """Call in helpers every so often, up to a limit."""
        self.summon_timer -= dt
        if self.summon_timer > 0:
            return
        self.summon_timer = interval
        for kind in kinds:
            if len(self.world.enemies) < most + 1:
                self.world.spawn(kind)

    # ---- movement -------------------------------------------------------

    def distance(self):
        e, p = self.enemy, self.world.player
        return hypot(p.pos[0] - e.pos[0], p.pos[2] - e.pos[2])

    def walk(self, goal, speed, dt, stop=0.0):
        """Take a step towards a goal. Returns the distance that was left."""
        e = self.enemy
        dx, dz = goal[0] - e.pos[0], goal[1] - e.pos[2]
        dist = hypot(dx, dz) or 1e-9
        e.moving = dist > stop
        if not e.moving:
            self.face_player(dt)
            return dist
        self.nav.update(*goal)
        way = (self.nav.direction(e.pos[0], e.pos[2]) if dist > 1.5 else None) or (dx / dist, dz / dist)
        step = min(speed * dt, dist)
        e.pos[0] += way[0] * step
        e.pos[2] += way[1] * step
        self.turn(way, dt)
        return dist

    def face_player(self, dt, rate=12):
        e, p = self.enemy, self.world.player
        self.turn((p.pos[0] - e.pos[0], p.pos[2] - e.pos[2]), dt, rate)

    def turn(self, way, dt, rate=12):
        e = self.enemy
        turn = (atan2(way[0], way[1]) - e.yaw + pi) % (2 * pi) - pi
        e.yaw += turn * (1 - exp(-rate * dt))
