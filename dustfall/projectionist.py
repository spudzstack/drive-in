"""The Projectionist: a four-armed giant with a projector lamp for a heart.

His hide shrugs off most of a bullet. The lamp takes double damage, but only while it is open:

    advance  walk at the player until an attack is ready
    sweep    slash at close range, with the blades on one back arm
    slam     bring the spiked fist down, sending out a shockwave to jump over
    open     get his breath back with the lamp uncovered
    charge   uncover the lamp and warm it up, once he has lost the fist or is hurt
    beam     burn whatever the lamp points at, turning slowly after the player

Each back arm can be shot off, taking its attack with it. Below BLACKOUT_AT health he puts out
every light in the lot and calls for runners.
"""

from math import atan2, cos, hypot, inf, pi, sin

from . import config as cfg
from .boss import Boss
from .physics import can_see, make_box, ray_box, ray_sphere, ray_world

# Places on his body as (right-to-left, up, forward), before scaling
LAMP = (0, 1.25, 0.17)
ARMS = {  # An elbow and a wrist each
    "blade": ((-0.53, 1.89, -0.08), (-0.59, 1.75, 0.4)),
    "fist": ((0.53, 1.89, -0.08), (0.59, 1.75, 0.4)),
}


class Projectionist(Boss):
    ENTRANCE = (5, -22)  # Over the fence, from the movie screen

    def __init__(self, world, enemy):
        super().__init__(world, enemy)
        enemy.rising = cfg.PROJECTIONIST_CLIMB
        self.arms = {name: cfg.PROJECTIONIST_ARM for name in ARMS}
        self.ring = None  # The shockwave: [x, z, radius, has it hit the player]
        self.beam = None  # Where the beam starts and ends
        self.beam_tick = 0
        self.last_attack = ""
        self.summon_timer = cfg.PROJECTIONIST_SUMMON_TIME
        self.enter("advance")

    @property
    def exposed(self):
        return self.state in ("open", "charge", "beam")

    def place(self, spot):
        """A spot on his body, in the world."""
        e, s = self.enemy, self.enemy.spec.scale
        x, y, z = spot
        return (e.pos[0] + s * (x * cos(e.yaw) + z * sin(e.yaw)), s * y,
                e.pos[2] + s * (z * cos(e.yaw) - x * sin(e.yaw)))

    # ---- being shot -----------------------------------------------------

    def hit(self, origin, d):
        e, s = self.enemy, self.enemy.spec.scale
        body = ray_box(origin, d, make_box(e.pos[0], e.pos[2], 0.5 * s, 0.5 * s, 1.45 * s))
        found = [(body, "body"), (ray_sphere(origin, d, e.head, 0.19 * s), "head")]
        if self.exposed:
            lamp = ray_sphere(origin, d, self.place(LAMP), 0.17 * s)
            if lamp <= body + 0.4:  # Not through his back
                found.append((lamp - 0.4, "lamp"))
        for name in self.arms:
            found += [(ray_sphere(origin, d, self.place(spot), 0.17 * s), name) for spot in ARMS[name]]
        dist, part = min(found)
        return (max(0, dist), part) if dist < inf else (inf, "body")

    def damage(self, part, amount):
        amount *= cfg.PROJECTIONIST_ARMOUR[part]
        if part in self.arms:
            self.arms[part] -= amount
            if self.arms[part] <= 0:
                del self.arms[part]
                self.world.emit("arm_lost", part, self.place(ARMS[part][0]))
                if self.state in ("sweep", "slam"):
                    self.enter("open")
        return amount

    # ---- one tick -------------------------------------------------------

    def update(self, dt):
        w = self.world
        self.timer += dt
        self.look(dt)
        self.enemy.cooldown -= dt
        if w.power and self.share < cfg.PROJECTIONIST_BLACKOUT_AT:
            w.power = False
            w.lamps = [False] * len(w.lamps)
            w.emit("blackout")
            self.summon_timer = 1
        self.summon(dt, ("walker", "walker") if w.power else ("runner", "runner"),
                    cfg.PROJECTIONIST_SUMMON_TIME, cfg.PROJECTIONIST_MAX_HELPERS)
        self._spread_shockwave(dt)
        getattr(self, f"_{self.state}")(dt)

    def _rest(self):
        self.enemy.cooldown = self.enemy.spec.attack_interval * (1 if self.world.power else 0.6)
        self.enter("advance")

    def _advance(self, dt):
        e, p = self.enemy, self.world.player
        speed = e.spec.speed * (1 if self.world.power else 1.25)
        dist = self.walk((p.pos[0], p.pos[2]), speed, dt, stop=2.2)
        if e.cooldown > 0 or not e.sees_player:
            return
        reach = e.spec.attack_range if "blade" in self.arms else cfg.CLAW_RANGE
        ranged = []
        if "fist" in self.arms:
            ranged.append("slam")
        if "fist" not in self.arms or self.share < cfg.PROJECTIONIST_BEAM_AT:
            ranged.append("charge")
        if dist < reach and self.last_attack != "sweep":
            attack = "sweep"
        elif dist < cfg.SLAM_RANGE:
            attack = next((a for a in ranged if a != self.last_attack), ranged[0])
        else:
            return
        self.last_attack = attack
        self.enter(attack)
        self.world.emit(f"boss_{attack}")

    def _sweep(self, dt):
        e, w = self.enemy, self.world
        e.moving = False
        self.face_player(dt, 4)
        if self.timer < cfg.SWEEP_WINDUP:
            return
        armed = "blade" in self.arms
        reach = e.spec.attack_range if armed else cfg.CLAW_RANGE
        dx, dz = w.player.pos[0] - e.pos[0], w.player.pos[2] - e.pos[2]
        dist = hypot(dx, dz) or 1e-9
        in_front = (dx * sin(e.yaw) + dz * cos(e.yaw)) / dist > 0.3
        if dist < reach + 0.3 and in_front and can_see(e.head, w.player.eye, w.boxes):
            w.damage_player(e.spec.damage if armed else cfg.CLAW_DAMAGE, e.pos)
        self._rest()

    def _slam(self, dt):
        e = self.enemy
        e.moving = False
        self.face_player(dt, 4)
        if self.timer < cfg.SLAM_WINDUP:
            return
        s = e.spec.scale
        x, z = e.pos[0] + sin(e.yaw) * 0.7 * s, e.pos[2] + cos(e.yaw) * 0.7 * s
        self.ring = [x, z, 0.5, False]
        self.world.emit("slam", (x, 0.1, z))
        self.enter("open")

    def _open(self, dt):
        self.enemy.moving = False
        if self.timer > cfg.LAMP_OPEN_TIME:
            self._rest()

    def _charge(self, dt):
        self.enemy.moving = False
        if self.timer < cfg.BEAM_CHARGE - 0.35:  # Then he commits, which gives time to step aside
            self.face_player(dt, 6)
        elif self.timer >= cfg.BEAM_CHARGE:
            self.beam_tick = 0
            self.enter("beam")
            self.world.emit("beam")

    def _beam(self, dt):
        e, w, p = self.enemy, self.world, self.world.player
        e.moving = False
        if self.timer > cfg.BEAM_TIME:
            self.beam = None
            self._rest()
            return
        off = (atan2(p.pos[0] - e.pos[0], p.pos[2] - e.pos[2]) - e.yaw + pi) % (2 * pi) - pi
        most = cfg.BEAM_TURN * (1 if w.power else 1.25) * dt
        e.yaw += max(-most, min(most, off))
        start = self.place(LAMP)
        slope = (p.chest[1] - start[1]) / max(2, self.distance())
        length = hypot(1, slope)
        d = (sin(e.yaw) / length, slope / length, cos(e.yaw) / length)
        reach = min(60, ray_world(start, d, w.boxes))
        self.beam = (start, tuple(start[i] + d[i] * reach for i in range(3)))
        self.beam_tick -= dt
        along = ray_sphere(start, d, p.chest, cfg.BEAM_RADIUS)
        if along < reach and self.beam_tick <= 0 and can_see(start, p.chest, w.boxes):
            self.beam_tick = cfg.BEAM_TICK
            w.damage_player(cfg.BEAM_DAMAGE, e.pos)

    def _spread_shockwave(self, dt):
        if not self.ring:
            return
        w, p = self.world, self.world.player
        x, z, before, landed = self.ring
        now = before + cfg.SHOCKWAVE_SPEED * dt
        self.ring[2] = now
        dist = hypot(p.pos[0] - x, p.pos[2] - z)
        low = p.pos[1] < cfg.SHOCKWAVE_CLEARANCE
        if not landed and before - 0.3 <= dist < now + 0.3 and low:
            if can_see((x, 0.3, z), (p.pos[0], 0.3, p.pos[2]), w.boxes):  # Crates are cover too
                self.ring[3] = True
                w.damage_player(cfg.SHOCKWAVE_DAMAGE, (x, 0, z))
        if now > cfg.SLAM_RANGE + 2:
            self.ring = None
