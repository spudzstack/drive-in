"""Gentle aim help for touch screens, where a thumb is less precise than a mouse."""

from math import atan2, exp, hypot, pi

from .physics import can_see

REACH = 30  # Metres
CONE = 0.05  # Radians either side of the crosshair, plus a zombie's own apparent width
WIDTH = 0.55
PULL = 3.5  # How quickly the aim drifts onto a target. Higher is stickier
GRIP = 0.55  # Look speed while on a target


def aim_help(world, dt):
    """How far to turn towards the zombie near the crosshair, and how much to slow looking.

    Returns (yaw, pitch, look speed). Pitch is left alone anywhere between a zombie's
    waist and the top of its head, so headshots are still up to the player.
    """
    p = world.player
    ex, ey, ez = p.eye
    best, best_off = None, 1
    for e in world.enemies:
        dx, dz = e.pos[0] - ex, e.pos[2] - ez
        distance = hypot(dx, dz)
        if e.rising > 0 or not 0.5 < distance < REACH:
            continue
        yaw = (atan2(-dx, -dz) - p.yaw + pi) % (2 * pi) - pi
        scale = e.spec.scale
        low = atan2(e.pos[1] + 0.9 * scale - ey, distance)
        high = atan2(e.pos[1] + 1.75 * scale - ey, distance)
        pitch = max(low - p.pitch, 0) + min(high - p.pitch, 0)
        off = hypot(yaw, pitch) / (CONE + WIDTH * scale / distance)
        if off < best_off:
            best, best_off = (e, yaw, pitch), off
    if not best or not can_see(p.eye, best[0].head, world.boxes):
        return 0, 0, 1
    _, yaw, pitch = best
    share = 1 - exp(-PULL * dt)
    return yaw * share, pitch * share, GRIP
