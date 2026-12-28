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
}

ENEMIES = {
    "scout": EnemySpec("Scout", 60, 3.2, 0.45, 1.0, 100, 9, 20, 1.9, True),
    "runner": EnemySpec("Runner", 35, 6.0, 0.4, 0.96, 75, 12, 1.7, 0.9, False),
    "brute": EnemySpec("Brute", 280, 1.9, 0.6, 1.18, 300, 11, 24, 2.8, True, 3),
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

BOLT_SPEED = 17.0
MAX_ALIVE = 12
WAVE_BREAK = 4.0
PICKUP_LIFETIME = 25.0


def wave_roster(wave):
    """Enemy kinds for a wave, in spawn order."""
    roster = ["scout"] * (3 + wave)
    if wave >= 2:
        roster += ["runner"] * (wave * 2 - 1)
    if wave >= 3:
        roster += ["brute"] * ((wave - 1) // 2)
    return roster
