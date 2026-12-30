import time
import unittest
from math import atan2, hypot, inf, pi

from dustfall import arena, config as cfg
from dustfall.assist import aim_help
from dustfall.music import BOSS, FILMS, JUKEBOX
from dustfall.navigation import FlowField
from dustfall.reloading import cues, load_shells, swap_magazine
from dustfall.physics import make_box, move_body, overlaps, ray_box, ray_sphere, resolve_circle
from dustfall.projectionist import ARMS, LAMP
from dustfall.web.presence import Presence, bearing
from dustfall.web.quality import HIGHEST, LOWEST, Quality
from dustfall.simulation import Controls, World

DT = 1 / 60


def aim_at(world, point):
    p = world.player
    ex, ey, ez = p.eye
    dx, dy, dz = point[0] - ex, point[1] - ey, point[2] - ez
    p.yaw = atan2(-dx, -dz)
    p.pitch = atan2(dy, hypot(dx, dz))


def quiet_world():
    """A world in which no waves start."""
    world = World(seed=1)
    world.break_timer = inf
    return world


class AimHelpTests(unittest.TestCase):
    def setUp(self):
        self.world = quiet_world()
        self.world.boxes = []
        self.world.player.pos[:] = [0, 0, 0]
        self.enemy = self.world.spawn("walker", (0, -8))
        self.enemy.rising = 0

    def settle(self, yaw, pitch=0.0):
        p = self.world.player
        p.yaw, p.pitch = yaw, pitch
        for _ in range(120):
            d_yaw, d_pitch, self.look_speed = aim_help(self.world, DT)
            p.turn(d_yaw, d_pitch)
        return p.yaw, p.pitch

    def test_near_misses_drift_onto_the_zombie_from_either_side(self):
        for yaw in (0.08, -0.08, 2 * pi + 0.08):
            settled, _ = self.settle(yaw)
            self.assertAlmostEqual(settled % (2 * pi), 0 if settled >= 0 else 2 * pi, delta=0.01)
            self.assertLess(self.look_speed, 1)

    def test_height_is_left_to_the_player_between_waist_and_head(self):
        self.assertEqual(self.settle(0, -0.02)[1], -0.02)
        self.assertLess(self.settle(0, 0.1)[1], 0.03)

    def test_no_help_when_aiming_elsewhere_or_through_walls(self):
        self.assertEqual(self.settle(0.6)[0], 0.6)
        self.world.boxes = [make_box(0, -4, 6, 1, 4)]
        self.assertEqual(self.settle(0.08)[0], 0.08)


class MusicTests(unittest.TestCase):
    def test_notes_fit_their_tune(self):
        for tune in (*JUKEBOX, *FILMS, BOSS):
            for beat, length, pitch, instrument, loud in tune.notes:
                self.assertTrue(0 <= beat and beat + length <= tune.beats + 0.01, (tune.name, beat, length))
                self.assertTrue(0 < loud <= 1, tune.name)
                if instrument not in ("hat", "snare", "kick"):
                    self.assertTrue(24 <= pitch <= 96, (tune.name, pitch))

    def test_films_last_as_long_as_their_pictures(self):
        for tune in FILMS:
            self.assertAlmostEqual(tune.seconds, 8)


class QualityTests(unittest.TestCase):
    @staticmethod
    def play(quality, seconds, frame_time):
        elapsed = 0
        while elapsed < seconds:
            dt = frame_time(quality.ratio)
            quality.frame(dt)
            elapsed += dt

    def test_slow_drawing_lowers_the_resolution_until_it_is_smooth(self):
        quality = Quality(1.5, lambda ratio: None)
        self.play(quality, 20, lambda ratio: 0.02 * ratio ** 2)
        self.assertLess(quality.ratio, 1.5)
        self.assertGreater(quality.ratio, LOWEST)

    def test_a_capped_frame_rate_keeps_the_picture_sharp(self):
        quality = Quality(1.5, lambda ratio: None)
        self.play(quality, 25, lambda ratio: 1 / 30)
        self.assertEqual(quality.ratio, 1.5)

    def test_fast_phones_get_a_sharper_picture(self):
        for screen, expected in ((3, HIGHEST), (2, 2), (1, 1.5)):
            quality = Quality(1.5, lambda ratio: None, screen)
            self.play(quality, 20, lambda ratio: 1 / 60)
            self.assertEqual(quality.ratio, expected)

    def test_a_step_too_far_is_taken_back_once_and_for_all(self):
        changes = []
        quality = Quality(1.5, changes.append)
        self.play(quality, 60, lambda ratio: max(1 / 60, 0.004 * ratio ** 2))  # 2.5 is too much
        self.assertEqual(changes, [2.0, 2.5, 2.0])

    def test_hiccups_do_not_soften_the_picture(self):
        quality = Quality(1.5, lambda ratio: None)
        for _ in range(8):
            self.play(quality, 1.6, lambda ratio: 1 / 60)
            quality.frame(0.2)
            quality.frame(0.15)
        self.assertEqual(quality.ratio, HIGHEST)

    def test_a_phone_that_gets_hot_settles_lower(self):
        quality = Quality(1.5, lambda ratio: None)
        self.play(quality, 20, lambda ratio: 1 / 60)
        self.play(quality, 60, lambda ratio: max(1 / 60, 0.007 * ratio ** 2))
        self.assertEqual(quality.ratio, HIGHEST * 0.7)


class PhysicsTests(unittest.TestCase):
    def test_walls_stop_movement_but_allow_sliding(self):
        wall = make_box(0, -2, 10, 1, 3)
        pos, vel = [0, 0, 0], [3, 0, -6]
        for _ in range(60):
            vel[2] = -6
            move_body(pos, vel, 0.35, 1.75, [wall], DT)
        self.assertAlmostEqual(pos[2], -1.15)
        self.assertAlmostEqual(pos[0], 3)

    def test_lands_on_top_of_a_box(self):
        pos, vel, grounded = [0, 3, 0], [0, 0, 0], False
        for _ in range(120):
            vel[1] -= 22 * DT
            grounded = move_body(pos, vel, 0.35, 1.75, [make_box(0, 0, 2, 2, 1.1)], DT)
        self.assertTrue(grounded)
        self.assertAlmostEqual(pos[1], 1.1)

    def test_rays(self):
        box = make_box(0, -5, 2, 2, 2)
        self.assertAlmostEqual(ray_box((0, 1, 0), (0, 0, -1), box), 4)
        self.assertEqual(ray_box((0, 1, 0), (0, 0, 1), box), inf)
        self.assertAlmostEqual(ray_sphere((0, 0, 0), (0, 0, -1), (0, 0, -5), 1), 4)
        self.assertEqual(ray_sphere((0, 0, 0), (0, 0, 1), (0, 0, -5), 1), inf)

    def test_circle_is_pushed_out_even_from_the_centre(self):
        for start in ([0.9, 0, 0], [0, 0, 0]):
            resolve_circle(start, 0.5, [make_box(0, 0, 2, 2, 2)])
            self.assertGreaterEqual(max(abs(start[0]), abs(start[2])), 1.5 - 1e-6)


class ArenaTests(unittest.TestCase):
    def test_every_spawn_can_reach_the_player(self):
        nav = FlowField(arena.HALF, arena.COLLIDERS)
        nav.update(*arena.PLAYER_START)
        for x, z in arena.SPAWNS:
            self.assertGreater(nav.dist[nav.cell(x, z)], 0)

    def test_nothing_starts_inside_a_box(self):
        for x, z in [arena.PLAYER_START, *arena.SPAWNS]:
            for box in arena.COLLIDERS:
                self.assertFalse(overlaps([x, 0, z], 1.6, 1.75, box), (x, z))

    def test_cars_are_climbable_and_tall_cover_is_not(self):
        peak = cfg.JUMP_SPEED ** 2 / (2 * cfg.GRAVITY)
        self.assertGreater(peak, arena.HOOD)
        self.assertGreater(arena.HOOD + peak, arena.CAR)
        self.assertLess(arena.CAR, 1.6)  # Zombies can still reach a player on the roof
        self.assertLess(arena.CAR + peak, arena.TALL)


class WeaponTests(unittest.TestCase):
    def test_headshot_hurts_more_and_kill_scores(self):
        body, head = quiet_world(), quiet_world()
        for world, height in ((body, 0.8), (head, 1.6)):
            enemy = world.spawn("walker", at=(0, 15))
            aim_at(world, (0, height, 15))
            world.player.yaw = pi
            world._fire(world.weapon)
            world.health_left = enemy.health
        self.assertEqual(body.health_left, 60 - 26)
        self.assertEqual(head.health_left, 60 - 52)
        head._fire(head.weapon)
        self.assertEqual((head.kills, head.score, head.enemies), (1, 150, []))

    def test_cover_blocks_shots(self):
        world = quiet_world()
        world.player.pos[:] = [0, 0, 0]
        enemy = world.spawn("walker", at=(0, -10))  # Behind the projection booth
        world._fire(world.weapon)
        self.assertEqual(enemy.health, 60)

    def test_reload_moves_rounds_from_reserve(self):
        world = quiet_world()
        world.select(1)
        world.weapon.ammo, world.weapon.reserve = 10, 12
        world.reload()
        for _ in range(int(2 / DT)):
            world.step(DT, Controls())
        self.assertEqual((world.weapon.ammo, world.weapon.reserve), (22, 0))

    def test_aiming_is_steadier_but_slower(self):
        hip, aimed = quiet_world(), quiet_world()
        for world, aim in ((hip, False), (aimed, True)):
            world.select(1)
            for _ in range(30):
                world.step(DT, Controls(right=1, sprint=True, aim=aim))
        self.assertEqual((hip.sights, aimed.sights), (0, 1))
        self.assertLess(aimed.spread(), hip.spread() * 0.5)
        self.assertLess(aimed.player.vel[0], hip.player.vel[0] * 0.7)

    def test_reloading_and_switching_lower_the_sights(self):
        world = quiet_world()
        world.weapon.ammo = 1
        for _ in range(20):
            world.step(DT, Controls(aim=True))
        self.assertEqual(world.sights, 1)
        world.reload()
        for _ in range(20):
            world.step(DT, Controls(aim=True))
        self.assertEqual(world.sights, 0)
        for _ in range(int(1.2 / DT)):
            world.step(DT, Controls(aim=True))
        self.assertEqual(world.sights, 1)  # Comes back up after the reload
        world.select(1)
        self.assertEqual(world.sights, 0)

    def test_only_automatic_weapons_repeat_while_held(self):
        for slot, expected in ((0, 1), (1, 5)):
            world = quiet_world()
            world.select(slot)
            world.fire_timer = 0
            full = world.weapon.ammo
            for i in range(28):
                world.step(DT, Controls(fire=True, fire_pressed=i == 0))
            used = full - world.weapon.ammo
            self.assertTrue(used == 1 if slot == 0 else used >= expected - 1, used)


class ReloadTests(unittest.TestCase):
    def test_everything_starts_and_ends_in_place(self):
        for t in (0, 1):
            hand, out, bolt = swap_magazine(t)
            self.assertAlmostEqual(hand, 0)
            self.assertAlmostEqual(out, 0)
            self.assertAlmostEqual(bolt, 0)
            self.assertAlmostEqual(load_shells(t, 6)[0], 0)

    def test_the_hand_holds_the_magazine_whenever_it_is_out(self):
        for i in range(101):
            hand, out, bolt = swap_magazine(i / 100)
            if out > 0.001:
                self.assertGreater(hand, 0.99, i)
            self.assertTrue(bolt == 0 or out < 0.001)

    def test_each_sound_plays_once_whatever_the_frame_rate(self):
        for steps in (9, 60, 200):
            for shells, expected in ((0, ["out", "in", "bolt"]), (1, ["shell"]), (6, ["shell"] * 6)):
                heard = [c for i in range(steps) for c in cues(i / steps, (i + 1) / steps, shells)]
                self.assertEqual(heard, expected)


class BurstTests(unittest.TestCase):
    def fire(self, seconds, ammo=30, held=True):
        world = quiet_world()
        world.select(list(cfg.WEAPONS).index("m16a4"))
        world.fire_timer = 0
        world.weapon.ammo = ammo
        for i in range(round(seconds / DT)):
            world.step(DT, Controls(fire=held or i == 0, fire_pressed=i == 0))
        return world

    def test_one_pull_fires_three_rounds_held_or_not(self):
        for held in (True, False):
            self.assertEqual(self.fire(1, held=held).weapon.ammo, 27)

    def test_a_burst_ends_with_the_magazine(self):
        world = self.fire(3, ammo=2)
        self.assertEqual((world.weapon.ammo, world.burst_left), (30, 0))

    def test_switching_guns_stops_a_burst(self):
        world = self.fire(DT)
        world.select(0)
        full = world.weapon.ammo
        for _ in range(60):
            world.step(DT, Controls())
        self.assertEqual(world.weapon.ammo, full)

    def test_no_gun_far_outclasses_the_others(self):
        rates = {}
        for name, s in cfg.WEAPONS.items():
            if name not in ("pistol", "shotgun"):
                ticks = lambda t: -(-t // DT) * DT
                cycle = ticks(s.interval) * (s.burst - 1) + ticks(s.interval if s.burst == 1 else s.burst_rest)
                rates[name] = s.damage * s.burst / cycle
        self.assertLess(max(rates.values()) / min(rates.values()), 1.35, rates)


def boss_world(seed=5, wave=cfg.BOSS_EVERY):
    world = World(seed=seed)
    world.wave = wave - 1
    world.break_timer = DT / 2
    world.step(DT, Controls())
    world.boss.enemy.rising = 0
    return world


class UsherTests(unittest.TestCase):
    def test_boss_arrives_on_his_wave_and_grows(self):
        world = boss_world()
        self.assertEqual([e.kind for e in world.enemies], ["usher"])
        self.assertIn(("boss", "The Usher"), world.events)
        later = boss_world(wave=cfg.BOSS_EVERY * 3)
        self.assertEqual(later.boss.enemy.kind, "usher")
        self.assertGreater(later.boss.max_health, world.boss.max_health)

    def test_flashlight_slows_him_until_he_flees(self):
        travelled = {}
        for lit in (True, False):
            world = boss_world()
            boss = world.boss
            boss.summon_timer = inf
            world.player.pos[:] = [0, 0, 22]
            boss.enemy.pos[:] = [0, 0, 11]
            world.player.yaw = 0 if lit else pi  # Facing him, or away
            boss.enter("hunt")
            for _ in range(30):
                world.step(DT, Controls())
            travelled[lit] = boss.enemy.pos[2] - 11
            if lit:
                self.assertTrue(boss.enemy.lit)
                world.player.pos[:] = [0, 0, 22]
                for _ in range(int(cfg.USHER_DAZZLE_TIME / DT)):
                    aim_at(world, (boss.enemy.pos[0], 1.6, boss.enemy.pos[2]))
                    world.step(DT, Controls())
                self.assertEqual(boss.state, "flee")
        self.assertLess(travelled[True], travelled[False] * 0.6)

    def test_he_breaks_lamps_then_cuts_the_power(self):
        world = boss_world()
        world.boss.summon_timer = inf
        for _ in range(int(20 / DT)):
            world.player.health = cfg.PLAYER_HEALTH
            world.step(DT, Controls())
        self.assertLess(sum(world.lamps), 3)
        world.boss.enemy.health = world.boss.max_health * 0.3
        world.step(DT, Controls())
        self.assertFalse(world.power)
        self.assertIn(("blackout",), world.events)

    def test_a_careful_fighter_wins_and_the_lights_return(self):
        """Several full fights, played by a bot that can miss."""
        for seed in range(6):
            world = boss_world(seed)
            world.select(1)
            hits_taken, seconds = 0, 0
            while world.boss and seconds < 240:
                seconds += DT
                p, boss = world.player, world.boss.enemy
                hits_taken += p.health < cfg.PLAYER_HEALTH
                p.health = cfg.PLAYER_HEALTH
                seen = [e for e in world.enemies if e.sees_player]
                fire = bool(seen)
                if seen:
                    target = boss if boss in seen else seen[0]
                    aim_at(world, (target.pos[0], target.spec.scale, target.pos[2]))
                if world.weapon.ammo == 0 and world.weapon.reserve == 0:
                    world.select(0)
                world.step(DT, Controls(fire=fire, fire_pressed=fire and int(seconds * 60) % 14 == 0))
                self.assertLess(max(abs(boss.pos[0]), abs(boss.pos[2])), arena.HALF)
            self.assertIsNone(world.boss, f"seed {seed}")
            self.assertTrue(all(world.lamps) and world.power and world.flashlight)
            self.assertEqual(world.enemies, [])
            print(f"\n  boss fight {seed}: {seconds:.0f}s, hit {hits_taken} times", end="")

    def test_he_kills_a_player_who_does_nothing(self):
        world = boss_world()
        for _ in range(int(90 / DT)):
            world.step(DT, Controls())
        self.assertTrue(world.over)


def boss_world_or_none(wave):
    world = World(seed=5)
    world.wave, world.break_timer = wave - 1, DT / 2
    world.step(DT, Controls())
    return world.boss


def giant_world(seed=5):
    world = boss_world(seed, cfg.BOSS_EVERY * 2)
    world.boss.summon_timer = inf
    world.player.pos[:] = [0, 0, 22]
    world.boss.enemy.pos[:] = [0, 0, 12]
    world.boss.enemy.yaw = 0
    return world


class ProjectionistTests(unittest.TestCase):
    def shoot(self, world, point):
        """Damage done by one rifle shot at a point."""
        world.select(1)
        world.sights = 1
        before = world.boss.enemy.health
        aim_at(world, point)
        d = world.player.aim()
        enemy, _, part = world._hit_enemy(world.player.eye, d, inf)
        self.assertIs(enemy, world.boss.enemy)
        world._damage_enemy(enemy, world.boss.damage(part, 19), False)
        return part, before - world.boss.enemy.health

    def test_boss_schedule(self):
        found = {}
        for wave in range(1, 21):
            boss = boss_world_or_none(wave)
            if boss:
                found[wave] = (boss.enemy.kind, boss.max_health / boss.enemy.spec.health)
        self.assertEqual(found, {5: ("usher", 0.65), 10: ("projectionist", 1),
                                 15: ("usher", 1.5), 20: ("projectionist", 1.5)})

    def test_he_takes_turns_with_the_usher(self):
        world = boss_world(wave=cfg.BOSS_EVERY * 2)
        self.assertEqual(world.boss.enemy.kind, "projectionist")
        self.assertEqual(world.boss.max_health, cfg.ENEMIES["projectionist"].health)

    def test_lamp_is_only_weak_while_open(self):
        world = giant_world()
        boss = world.boss
        part, closed = self.shoot(world, boss.place(LAMP))
        self.assertEqual(part, "body")
        boss.enter("open")
        part, opened = self.shoot(world, boss.place(LAMP))
        self.assertEqual(part, "lamp")
        self.assertGreater(opened, closed * 5)
        boss.enemy.yaw = pi  # From behind, his body is in the way
        self.assertEqual(self.shoot(world, boss.place(LAMP))[0], "body")

    def test_gun_damage_to_each_boss(self):
        """Fires the real gun, as the rules above only cover part of the way there."""
        rifle = cfg.WEAPONS["rifle"].damage
        armour = cfg.PROJECTIONIST_ARMOUR
        giant = cfg.BOSS_EVERY * 2
        for wave, state, spot, expected in (
            (giant, "advance", "head", rifle * armour["head"]), (giant, "open", LAMP, rifle * armour["lamp"]),
            (giant, "advance", ARMS["blade"][0], rifle), (cfg.BOSS_EVERY, "stalk", "head", rifle * cfg.HEADSHOT),
        ):
            world = boss_world(wave=wave)
            boss = world.boss
            world.player.pos[:], boss.enemy.pos[:], boss.enemy.yaw = [0, 0, 22], [0, 0, 16], 0
            boss.enter(state)
            world.select(1)
            world.spread = lambda: 0
            aim_at(world, boss.enemy.head if spot == "head" else boss.place(spot))
            world._fire(world.weapon)
            self.assertAlmostEqual(boss.max_health - boss.enemy.health, expected, places=5)

    def test_arms_come_off_and_bring_on_the_beam(self):
        world = giant_world()
        boss = world.boss
        for name in ("blade", "fist"):
            for _ in range(200):
                if name not in boss.arms:
                    break
                self.assertEqual(self.shoot(world, boss.place(ARMS[name][0]))[0], name)
            self.assertIn("arm_lost", [e[0] for e in world.events])
        self.assertEqual(boss.arms, {})
        states = set()
        for _ in range(int(12 / DT)):
            world.player.health = cfg.PLAYER_HEALTH
            world.step(DT, Controls())
            states.add(boss.state)
        self.assertIn("beam", states)
        self.assertNotIn("slam", states)

    def shockwave_damage(self, jump=False, at=(0, 0, 22)):
        world = giant_world()
        world.player.pos[:] = list(at)
        world.boss.enter("slam")
        for _ in range(int(3 / DT)):
            ring = world.boss.ring
            near = ring and hypot(at[0] - ring[0], at[2] - ring[1]) - ring[2] < 2
            world.step(DT, Controls(jump=bool(jump and near)))
        return cfg.PLAYER_HEALTH - world.player.health

    def test_shockwave_can_be_jumped(self):
        self.assertEqual(self.shockwave_damage(), cfg.SHOCKWAVE_DAMAGE)
        self.assertEqual(self.shockwave_damage(jump=True), 0)

    def beam_damage(self, controls=Controls(), at=(0, 0, 22)):
        world = giant_world()
        world.player.pos[:] = list(at)
        world.boss.enter("charge")
        for _ in range(int(4.3 / DT)):
            world.step(DT, controls(world) if callable(controls) else controls)
        return cfg.PLAYER_HEALTH - world.player.health

    def test_beam_burns_but_can_be_avoided(self):
        still = self.beam_damage()
        self.assertGreater(still, 60)
        # Circling him up close outruns it, and tall cover stops it

        def circle(world):
            aim_at(world, world.boss.enemy.head)
            return Controls(right=1)

        self.assertLess(self.beam_damage(circle, at=(0, 0, 17)), still / 3)
        self.assertEqual(self.beam_damage(at=(-16, 0, 16)), 0)

    def test_fights_can_be_won(self):
        """A bot shoots what a player would: an open lamp, then the arms, then the body."""
        for seed in range(6):
            world = boss_world(seed, cfg.BOSS_EVERY * 2)
            world.boss.enemy.rising = cfg.PROJECTIONIST_CLIMB
            world.select(1)
            taken, seconds, states, last_seen = 0, 0, set(), 0
            while world.boss and seconds < 240:
                seconds += DT
                p, boss, e = world.player, world.boss, world.boss.enemy
                taken += cfg.PLAYER_HEALTH - p.health
                p.health = cfg.PLAYER_HEALTH
                states.add(boss.state)
                if e.sees_player:
                    last_seen = seconds
                self.assertLess(seconds - last_seen, 25, "stuck out of sight")
                seen = [x for x in world.enemies if x.sees_player and x.rising <= 0]
                if seen:
                    near = [x for x in seen if x is not e and hypot(x.pos[0] - p.pos[0], x.pos[2] - p.pos[2]) < 5]
                    if near or e not in seen:
                        t = (near or seen)[0]
                        aim_at(world, (t.pos[0], t.spec.scale, t.pos[2]))
                    elif boss.exposed:
                        aim_at(world, boss.place(LAMP))
                    elif boss.arms:
                        aim_at(world, boss.place(ARMS[next(iter(boss.arms))][0]))
                    else:
                        aim_at(world, (e.pos[0], 2, e.pos[2]))
                if world.weapon.ammo == 0 and world.weapon.reserve == 0:
                    world.select(2 if world.current == 1 else 0)
                fire = bool(seen)
                world.step(DT, Controls(fire=fire, fire_pressed=fire and int(seconds * 60) % 14 == 0))
                self.assertLess(max(abs(e.pos[0]), abs(e.pos[2])), arena.HALF)
            self.assertIsNone(world.boss, f"seed {seed}")
            self.assertTrue(all(world.lamps) and world.power)
            print(f"\n  giant fight {seed}: {seconds:.0f}s, {taken:.0f} damage standing still, {sorted(states)}", end="")


class PresenceTests(unittest.TestCase):
    def test_direction_as_heard(self):
        player = World(seed=1).player
        player.pos[:] = [0, 0, 0]
        for yaw in (0, 1.1, -2.5):
            player.yaw = yaw
            fx, _, fz = player.aim()
            _, right, ahead = bearing(player, fx * 5, fz * 5)
            self.assertAlmostEqual(right, 0, places=6)
            self.assertAlmostEqual(ahead, 1, places=6)
            _, right, _ = bearing(player, -fz * 5, fx * 5)
            self.assertAlmostEqual(right, 1, places=6)

    def test_he_is_heard_during_a_fight(self):
        steps, whispers = [], []

        class Recorder:
            def footstep(self, *args, drag, heavy):
                steps.append(drag)

            def whisper(self, *args):
                whispers.append((now, args[0]))

        captions = []
        presence = Presence(Recorder(), lambda text, seconds: captions.append(text))
        world = boss_world()
        world.boss.summon_timer = inf
        for tick in range(int(60 / DT)):
            now = tick * DT
            world.player.health = cfg.PLAYER_HEALTH
            if now > 30:
                world.boss.enemy.health = world.boss.max_health * 0.3
            world.step(DT, Controls())
            presence.update(world, DT)
        self.assertGreater(len(steps), 60)
        self.assertGreater(len(whispers), 4)
        self.assertEqual(len(captions), len(whispers))
        times = [t for t, _ in whispers]
        self.assertGreaterEqual(min(b - a for a, b in zip(times, times[1:])), 4.4)
        print(f"\n  usher: {len(steps)} steps, whispers {[line for _, line in whispers]}", end="")


class CombatTests(unittest.TestCase):
    def test_damage_direction(self):
        world = quiet_world()  # Facing -z
        x, _, z = world.player.pos
        for offset, angle in (((0, -5), 0), ((5, 0), pi / 2), ((-5, 0), -pi / 2)):
            world.damage_player(1, (x + offset[0], 0, z + offset[1]))
            self.assertAlmostEqual(world.events[-1][1], angle)

    def test_claws_give_a_warning_and_can_be_dodged(self):
        for dodge in (False, True):
            world = quiet_world()
            x, _, z = world.player.pos
            enemy = world.spawn("walker", at=(x, z - 1.3))
            enemy.cooldown = 0
            while not enemy.windup:
                world.step(DT, Controls())
            self.assertEqual(world.player.health, cfg.PLAYER_HEALTH)
            if dodge:
                world.player.pos[2] += 4
            for _ in range(int(0.5 / DT)):
                world.step(DT, Controls())
            self.assertEqual(world.player.health < cfg.PLAYER_HEALTH, not dodge)

    def test_zombies_do_nothing_until_they_have_climbed_out(self):
        world = quiet_world()
        enemy = world.spawn("runner", at=(0, 20))
        for _ in range(int(cfg.RISE_TIME / DT) - 2):
            world.step(DT, Controls())
        self.assertEqual(enemy.pos, [0, 0, 20])
        for _ in range(30):
            world.step(DT, Controls())
        self.assertLess(enemy.pos[2], 19)

    def test_idle_player_is_eventually_killed(self):
        world = World(seed=3)
        for _ in range(int(180 / DT)):
            world.step(DT, Controls())
            if world.over:
                break
        self.assertTrue(world.over)
        self.assertEqual(world.events[-1], ("game_over",))

    def test_bot_survives_waves_and_world_stays_valid(self):
        """An invulnerable aimbot plays 8 waves. Nothing may get stuck or leave the map."""
        world = World(seed=7)
        started = time.perf_counter()
        ticks = 0
        while world.wave < 8 and ticks < 900 / DT:
            ticks += 1
            p = world.player
            p.health = cfg.PLAYER_HEALTH
            controls = Controls()
            seen = [e for e in world.enemies if e.sees_player]
            if seen:
                target = min(seen, key=lambda e: hypot(e.pos[0] - p.pos[0], e.pos[2] - p.pos[2]))
                aim_at(world, (target.pos[0], 0.8 * target.spec.scale, target.pos[2]))
                controls = Controls(right=1 if ticks % 240 < 120 else -1, fire=True, fire_pressed=True)
            world.step(DT, controls)
            for e in world.enemies:
                self.assertLess(max(abs(e.pos[0]), abs(e.pos[2])), arena.HALF)
            self.assertLess(max(abs(p.pos[0]), abs(p.pos[2])), arena.HALF)
        self.assertEqual(world.wave, 8)
        ms = (time.perf_counter() - started) / ticks * 1000
        print(f"\n  bot: {ticks * DT:.0f}s played, {world.kills} kills, {ms:.3f} ms per tick")


if __name__ == "__main__":
    unittest.main()
