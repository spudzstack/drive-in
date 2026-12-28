import time
import unittest
from math import atan2, hypot, inf, pi

from dustfall import arena, config as cfg
from dustfall.navigation import FlowField
from dustfall.physics import make_box, move_body, overlaps, ray_box, ray_sphere, resolve_circle
from dustfall.web.presence import Presence, bearing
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

    def test_crates_are_climbable_and_containers_are_not(self):
        peak = cfg.JUMP_SPEED ** 2 / (2 * cfg.GRAVITY)
        self.assertGreater(peak, 1.15)
        self.assertLess(1.1 + peak, 2.7)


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
        enemy = world.spawn("walker", at=(0, -10))  # Behind the centre container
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


def boss_world(seed=5):
    world = World(seed=seed)
    world.wave = cfg.BOSS_EVERY - 1
    world.break_timer = DT / 2
    world.step(DT, Controls())
    world.boss.enemy.rising = 0
    return world


class UsherTests(unittest.TestCase):
    def test_boss_arrives_on_his_wave_and_grows(self):
        world = boss_world()
        self.assertEqual([e.kind for e in world.enemies], ["usher"])
        self.assertIn(("boss", "The Usher"), world.events)
        later = World(seed=5)
        later.wave, later.break_timer = cfg.BOSS_EVERY * 2 - 1, DT / 2
        later.step(DT, Controls())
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
            def footstep(self, *args, drag):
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
