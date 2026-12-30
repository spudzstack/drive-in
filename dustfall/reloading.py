"""What the left hand and the magazine or shells do while a gun reloads.

`t` runs from 0 to 1 over the whole reload, so the movement always fits the time in `config.py`.
"""

from math import pi, sin


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def swap_magazine(t):
    """(hand on the magazine 0-1, magazine out 0-1, bolt pulled back 0-1)."""
    hand = ease(t / 0.13) - ease((t - 0.74) / 0.12)
    out = ease((t - 0.15) / 0.2) - ease((t - 0.46) / 0.24)
    bolt = sin((t - 0.84) / 0.12 * pi) if 0.84 < t < 0.96 else 0
    return hand, out, bolt


def load_shells(t, count):
    """(hand at the loading port 0-1, shell away from the port 0-1, shell pushed in 0-1)."""
    hand = ease(t / 0.1) - ease((t - 0.92) / 0.08)
    turn = max(0, min(0.9999, (t - 0.08) / 0.84)) * count % 1
    away = 1 - ease(turn / 0.5) + ease((turn - 0.8) / 0.2)
    pushed = ease((turn - 0.55) / 0.22)
    return hand, away, pushed


def cues(before, after, shells):
    """The sounds that fall between two moments: "out", "in", "bolt" or "shell"."""
    if shells:
        times = [("shell", 0.08 + 0.84 * (i + 0.7) / shells) for i in range(shells)]
    else:
        times = [("out", 0.17), ("in", 0.68), ("bolt", 0.88)]
    return [name for name, at in times if before < at <= after]
