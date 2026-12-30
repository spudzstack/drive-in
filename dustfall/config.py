"""Balance values. This is the file to edit when tuning the game."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WeaponSpec:
    name: str
    damage: float
    pellets: int
    interval: float  # seconds between shots
    magazine: int
    reserve: int | None  # None means unlimited
    reload: float
    spread: float  # radians, standing still
    kick: float  # radians of recoil per shot
    automatic: bool
    ammo_drop: int = 0
    zoom: float = 1.25  # magnification when aiming down sights
    aimed_spread: float = 0.3  # share of the spread that is left when aiming
    burst: int = 1  # shots for each pull of the trigger
    burst_rest: float = 0.2  # seconds after a burst


@dataclass(frozen=True)
class EnemySpec:
    name: str
    health: float
    speed: float
    radius: float
    scale: float
    score: int
    damage: float
    attack_range: float
    attack_interval: float
    ranged: bool
    burst: int = 1


WEAPONS = {
    "pistol": WeaponSpec("Pistol", 26, 1, 0.17, 12, None, 1.0, 0.006, 0.018, False),
    "rifle": WeaponSpec("Rifle", 19, 1, 0.095, 30, 120, 1.7, 0.014, 0.011, True, 30, zoom=1.5),
    "shotgun": WeaponSpec("Shotgun", 13, 9, 0.8, 6, 24, 2.0, 0.055, 0.05, False, 6, zoom=1.2, aimed_spread=0.7),
    "m16a4": WeaponSpec("M16A4", 25, 1, 0.065, 30, 90, 1.8, 0.008, 0.009, False, 15, zoom=1.65, burst=3),
    "p90": WeaponSpec("P90", 14, 1, 0.065, 50, 150, 2.3, 0.022, 0.006, True, 25, zoom=1.35),
    "ak47": WeaponSpec("AK-47", 28, 1, 0.115, 30, 90, 2.0, 0.017, 0.018, True, 15, zoom=1.4),
    "scarl": WeaponSpec("SCAR-L", 21, 1, 0.098, 30, 90, 1.9, 0.01, 0.008, True, 15, zoom=1.5),
}

ENEMIES = {
    "walker": EnemySpec("Walker", 60, 2.4, 0.42, 1.0, 100, 14, 1.7, 1.3, False),
    "runner": EnemySpec("Runner", 40, 6.2, 0.4, 0.96, 125, 11, 1.7, 1.0, False),
    "spitter": EnemySpec("Spitter", 85, 2.0, 0.48, 1.02, 175, 12, 18, 2.6, True),
    "brute": EnemySpec("Brute", 320, 2.7, 0.6, 1.22, 350, 30, 2.1, 1.8, False),
    "usher": EnemySpec("The Usher", 2800, 7.4, 0.5, 1.36, 5000, 26, 2.7, 1.5, False),
    "projectionist": EnemySpec("The Projectionist", 4400, 3.1, 0.75, 1.85, 8000, 24, 4.0, 1.7, False),
}

PLAYER_HEALTH = 100
PLAYER_RADIUS = 0.35
PLAYER_HEIGHT = 1.75
EYE_HEIGHT = 1.6
WALK_SPEED = 6.0
SPRINT_SPEED = 8.8
AIM_SPEED = 0.55  # share of walking speed kept when aiming
AIM_TIME = 0.16  # seconds to raise the sights
JUMP_SPEED = 7.6
GRAVITY = 22.0
HEADSHOT = 2.0

BOLT_SPEED = 13.0
RISE_TIME = 1.2  # seconds to climb out of the ground
WINDUP_TIME = 0.35  # warning before a claw attack lands
MAX_ALIVE = 14
WAVE_BREAK = 4.0
PICKUP_LIFETIME = 25.0

BOSS_EVERY = 5  # waves
BOSSES = ("usher", "projectionist")  # They take turns
BOSS_GROWTH = 0.5  # extra health each time one returns
BOSS_DEBUT = {"usher": 0.65}  # share of his health the first time, as he comes so early
FLASHLIGHT_RANGE = 24.0
FLASHLIGHT_ANGLE = 0.3  # radians from the centre of the beam
USHER_LIT_SPEED = 0.38  # share of his speed left in the flashlight
USHER_DAZZLE_TIME = 2.4  # seconds of light he can take before fleeing
USHER_FLEE_SPEED = 11.0
USHER_WINDUP = 0.45
USHER_BLACKOUT_AT = 0.4  # share of his health
USHER_SUMMON_TIME = 11.0
USHER_MAX_HELPERS = 4

PROJECTIONIST_CLIMB = 2.2  # seconds to get over the wall
PROJECTIONIST_ARM = 520  # health of each back arm
PROJECTIONIST_ARMOUR = {"body": 0.35, "head": 0.6, "lamp": 2.0, "blade": 1.0, "fist": 1.0}
PROJECTIONIST_BEAM_AT = 0.6  # share of his health; losing the fist also brings it on
PROJECTIONIST_BLACKOUT_AT = 0.35
PROJECTIONIST_SUMMON_TIME = 13.0
PROJECTIONIST_MAX_HELPERS = 4
SWEEP_WINDUP = 0.6
CLAW_RANGE = 2.9  # once the blades are gone
CLAW_DAMAGE = 15
SLAM_WINDUP = 1.0
SLAM_RANGE = 16.0
SHOCKWAVE_SPEED = 10.0
SHOCKWAVE_DAMAGE = 22
SHOCKWAVE_CLEARANCE = 0.35  # metres off the ground that avoid it
LAMP_OPEN_TIME = 2.6  # after a slam
BEAM_CHARGE = 1.4
BEAM_TIME = 2.8
BEAM_TURN = 0.42  # radians per second
BEAM_DAMAGE = 9  # every BEAM_TICK
BEAM_TICK = 0.25
BEAM_RADIUS = 0.5


def wave_roster(wave):
    """Enemy kinds for a wave, in spawn order."""
    roster = ["walker"] * (4 + wave * 2)
    if wave >= 2:
        roster += ["runner"] * (wave - 1)
    if wave >= 3:
        roster += ["spitter"] * (wave // 2)
    if wave >= 4:
        roster += ["brute"] * (wave // 3)
    return roster
