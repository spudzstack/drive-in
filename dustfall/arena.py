"""The drive-in as plain data: (kind, x, z, width, depth, height).

The movie screen is to the north (-z), beyond the fence. Cars can be climbed: hood first,
then roof. Both stay low enough for zombies to reach. Everything of 3 m or more cannot be
climbed, and gives full cover.
"""

from math import pi

from .physics import make_box

HALF = 26
CAR = 1.45  # Height of the roof
HOOD = 0.95
TALL = 3.1

PROPS = [
    # Middle of the lot
    ("projection", 0, -6, 4.4, 3, TALL),
    ("truck", -7, 2, 2.4, 6.5, TALL),
    ("rod", 0.8, 4, 5, 1.9, CAR),
    ("tyres", -3.6, -1.8, 1.3, 1.3, 1.1),
    ("tyres", 5, 0.5, 1.3, 1.3, 1.1),
    # Diner, with its sign and the posts under its canopy
    ("diner", 14.5, 1, 7, 11, 3.7),
    ("pylon", 13, -5, 1.4, 1, 6),
    ("jukebox", 10.6, 3.2, 0.8, 1.1, 1.9),
    ("post", 8, -3.5, 0.3, 0.3, 3.7),
    ("post", 8, 1, 0.3, 0.3, 3.7),
    ("post", 8, 5.5, 0.3, 0.3, 3.7),
    # Second row of cars, facing the screen
    ("car", -16.5, -10.5, 1.9, 5, CAR),
    ("car", -11, -10.5, 1.9, 5, CAR),
    ("rod", -5.5, -10.5, 1.9, 5, CAR),
    ("car", 5.5, -10.5, 1.9, 5, CAR),
    ("car", 11, -10.5, 1.9, 5, CAR),
    # Front row
    ("car", -14, -18.5, 1.9, 5, CAR),
    ("car", -8.5, -18.5, 1.9, 5, CAR),
    ("car", 3, -18.5, 1.9, 5, CAR),
    ("truck", 8.5, -18.5, 2.4, 6.5, TALL),
    ("rod", 14, -18.5, 1.9, 5, CAR),
    ("tyres", 18.5, -13, 1.3, 1.3, 1.1),
    # By the entrance
    ("tickets", 5, 16.5, 2.6, 2.6, TALL),
    ("truck", 14, 15.5, 6.5, 2.4, TALL),
    ("car", -5, 15.5, 5, 1.9, CAR),
    ("wrecks", -13, 16, 2.2, 5, TALL),
    ("tyres", 9.5, 11.5, 1.3, 1.3, 1.1),
    ("tyres", -18, 11, 1.3, 1.3, 1.1),
    # Flanks
    ("hoarding", -17, -1, 1, 8, TALL),
    ("tyres", -20.5, 4.5, 1.3, 1.3, 1.1),
    ("tyres", 21, -5, 1.3, 1.3, 1.1),
]

PERIMETER = [
    ("fence", 0, -HALF, HALF * 2 + 2, 1, 5),
    ("fence", 0, HALF, HALF * 2 + 2, 1, 5),
    ("fence", -HALF, 0, 1, HALF * 2 + 2, 5),
    ("fence", HALF, 0, 1, HALF * 2 + 2, 5),
]


def solid(kind, x, z, width, depth, height):
    """The boxes that stop players, zombies and bullets."""
    if kind not in ("car", "rod"):
        return [make_box(x, z, width, depth, height)]
    body = make_box(x, z, width, depth, HOOD)
    # The seats are a little behind the middle. Cars point to -z, or to -x when parked sideways.
    if width > depth:
        return [body, make_box(x + 0.35, z, 2, 1.5, height)]
    return [body, make_box(x, z + 0.35, 1.5, 2, height)]


COLLIDERS = [box for prop in PROPS + PERIMETER for box in solid(*prop)]

# Lamps on the fence: (x, z, direction the lamp faces)
LAMPS = [(-14, -25.4, 0), (14, 25.4, pi), (-25.4, 12, pi / 2), (25.4, -12, -pi / 2)]

PLAYER_START = (0, 10)
SPAWNS = [
    (-23, -23), (23, -23), (-23, 23), (23, 23),
    (0, -23), (0, 23), (-23, 0), (23, 0),
]
