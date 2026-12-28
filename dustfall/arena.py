"""The arena as plain data: (kind, x, z, width, depth, height).

Crates (1.1 m) can be jumped on. Containers and walls cannot.
"""

from math import pi

from .physics import make_box

HALF = 26

PROPS = [
    # Centre: a broken ring to fight around
    ("container", 0, -6, 7, 2.6, 2.7),
    ("container", -7, 2, 2.6, 7, 2.7),
    ("container", 7, 1, 2.6, 6, 2.7),
    ("crate", 0, 5, 2, 1.4, 1.1),
    ("crate", -3, -3.2, 1.4, 1.4, 1.1),
    # North yard
    ("container", -14, -15, 7, 2.6, 2.7),
    ("container", 13, -16, 2.6, 7, 2.7),
    ("crate", 5, -15, 2, 2, 1.1),
    ("crate", -5, -17, 1.4, 2, 1.1),
    ("crate", 17.5, -11, 1.4, 1.4, 1.1),
    # South yard
    ("container", 14, 15, 7, 2.6, 2.7),
    ("container", -13, 16, 2.6, 7, 2.7),
    ("crate", -4, 15, 2, 2, 1.1),
    ("crate", 5, 18, 2, 1.4, 1.1),
    ("crate", -18, 11, 1.4, 1.4, 1.1),
    # Flanks
    ("wall", -17, -3, 1, 8, 2.2),
    ("wall", 17, 3, 1, 8, 2.2),
    ("crate", -20.5, 3, 1.4, 1.4, 1.1),
    ("crate", 20.5, -4, 1.4, 1.4, 1.1),
]

PERIMETER = [
    ("wall", 0, -HALF, HALF * 2 + 2, 1, 5),
    ("wall", 0, HALF, HALF * 2 + 2, 1, 5),
    ("wall", -HALF, 0, 1, HALF * 2 + 2, 5),
    ("wall", HALF, 0, 1, HALF * 2 + 2, 5),
]

COLLIDERS = [make_box(*shape) for _kind, *shape in PROPS + PERIMETER]

# Lamps on the perimeter wall: (x, z, direction the lamp faces)
LAMPS = [(-14, -25.4, 0), (14, 25.4, pi), (-25.4, 12, pi / 2), (25.4, -12, -pi / 2)]

PLAYER_START = (0, 10)
SPAWNS = [
    (-23, -23), (23, -23), (-23, 23), (23, 23),
    (0, -23), (0, 23), (-23, 0), (23, 0),
]
