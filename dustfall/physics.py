"""Collision and ray helpers. Positions are mutable [x, y, z] lists, y is up."""

from math import hypot, inf, sqrt
from typing import NamedTuple

EPS = 1e-4


class Box(NamedTuple):
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float


def make_box(x, z, width, depth, height):
    """A box standing on the ground, centred on (x, z)."""
    return Box(x - width / 2, 0, z - depth / 2, x + width / 2, height, z + depth / 2)


def overlaps(pos, half, height, b):
    x, y, z = pos
    return (
        x + half > b.min_x + EPS and x - half < b.max_x - EPS
        and z + half > b.min_z + EPS and z - half < b.max_z - EPS
        and y + height > b.min_y + EPS and y < b.max_y - EPS
    )


def move_body(pos, vel, half, height, boxes, dt):
    """Move one axis at a time, sliding along walls. Returns True when standing."""
    for axis in (0, 2):
        v = vel[axis]
        if not v:
            continue
        pos[axis] += v * dt
        for b in boxes:
            if overlaps(pos, half, height, b):
                pos[axis] = b[axis] - half if v > 0 else b[axis + 3] + half
                vel[axis] = 0

    grounded = False
    pos[1] += vel[1] * dt
    for b in boxes:
        if overlaps(pos, half, height, b):
            if vel[1] <= 0:
                pos[1] = b.max_y
                grounded = True
            else:
                pos[1] = b.min_y - height
            vel[1] = 0
    if pos[1] <= 0:
        pos[1] = 0
        vel[1] = 0
        grounded = True
    return grounded


def resolve_circle(pos, radius, boxes):
    """Push a ground-level circle out of every box it overlaps."""
    for b in boxes:
        x, z = pos[0], pos[2]
        min_x, _, min_z, max_x, _, max_z = b
        if x <= min_x - radius or x >= max_x + radius or z <= min_z - radius or z >= max_z + radius:
            continue  # Nearly always, so check this first
        cx = min(max(x, min_x), max_x)
        cz = min(max(z, min_z), max_z)
        dx, dz = pos[0] - cx, pos[2] - cz
        d2 = dx * dx + dz * dz
        if d2 >= radius * radius:
            continue
        if d2 > EPS * EPS:
            d = sqrt(d2)
            pos[0] = cx + dx / d * radius
            pos[2] = cz + dz / d * radius
        else:  # Centre is inside the box: leave through the nearest face.
            _, axis, value = min(
                (pos[0] - b.min_x, 0, b.min_x - radius),
                (b.max_x - pos[0], 0, b.max_x + radius),
                (pos[2] - b.min_z, 2, b.min_z - radius),
                (b.max_z - pos[2], 2, b.max_z + radius),
            )
            pos[axis] = value


def ray_box(o, d, b):
    """Distance along a ray to a box, or infinity on a miss."""
    near, far = 0.0, inf
    for axis in (0, 1, 2):
        if abs(d[axis]) < 1e-9:
            if not b[axis] <= o[axis] <= b[axis + 3]:
                return inf
            continue
        t1 = (b[axis] - o[axis]) / d[axis]
        t2 = (b[axis + 3] - o[axis]) / d[axis]
        if t1 > t2:
            t1, t2 = t2, t1
        near = max(near, t1)
        far = min(far, t2)
        if near > far:
            return inf
    return near


def ray_sphere(o, d, centre, radius):
    """Distance along a unit ray to a sphere, or infinity on a miss."""
    x, y, z = o[0] - centre[0], o[1] - centre[1], o[2] - centre[2]
    q = x * x + y * y + z * z - radius * radius
    if q <= 0:
        return 0.0
    b = x * d[0] + y * d[1] + z * d[2]
    disc = b * b - q
    if b > 0 or disc < 0:
        return inf
    return -b - sqrt(disc)


def ray_world(o, d, boxes):
    """Distance to the nearest surface, including the ground at y = 0."""
    best = -o[1] / d[1] if d[1] < 0 else inf
    for b in boxes:
        best = min(best, ray_box(o, d, b))
    return best


def direction_to(a, b):
    """Unit vector from a to b, and the distance between them."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    dist = hypot(dx, dy, dz) or 1e-9
    return (dx / dist, dy / dist, dz / dist), dist


def can_see(a, b, boxes):
    d, dist = direction_to(a, b)
    return ray_world(a, d, boxes) >= dist - 0.01
