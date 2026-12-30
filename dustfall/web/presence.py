"""Lets the player hear where a boss is: footsteps, and the Usher's whispers once he hides."""

from math import cos, hypot, sin

STEP_LENGTH = 1.9  # metres
HEARING = 38.0  # metres
WHISPER_GAP = 4.5  # seconds, at least
LINES = ("Take your seat", "Sit down", "Shhh", "I see you")


def bearing(player, x, z):
    """Where a spot is, as heard by the player: (closeness 0 to 1, left -1 to right 1, ahead -1 to 1)."""
    dx, dz = x - player.pos[0], z - player.pos[2]
    dist = hypot(dx, dz)
    if dist < 0.01:
        return 1, 0, 1
    right = (cos(player.yaw) * dx - sin(player.yaw) * dz) / dist
    ahead = (-sin(player.yaw) * dx - cos(player.yaw) * dz) / dist
    return max(0, 1 - dist / HEARING), right, ahead


class Presence:
    def __init__(self, audio, caption, hush=lambda seconds: None):
        self.audio = audio
        self.caption = caption  # Shows a whisper as text, for anyone playing without sound
        self.hush = hush  # Turns the music down
        self.reset()

    def reset(self):
        self.last = None
        self.walked = 0
        self.bad_leg = False
        self.state = None
        self.quiet = 0
        self.said = 0

    def update(self, world, dt):
        boss = world.boss
        if not boss:
            if self.last:
                self.reset()
            return
        x, _, z = boss.enemy.pos
        close, right, ahead = bearing(world.player, x, z)
        if self.last and boss.enemy.moving and boss.enemy.rising <= 0:
            self.walked += hypot(x - self.last[0], z - self.last[1])
            if self.walked > STEP_LENGTH:
                self.walked = 0
                self.bad_leg = not self.bad_leg
                giant = boss.enemy.kind == "projectionist"
                self.audio.footstep(close, right, ahead, drag=self.bad_leg and not giant, heavy=giant)
        self.last = (x, z)

        self.quiet -= dt
        hid = boss.state == "stalk" and self.state != "stalk"
        self.state = boss.state
        if hid and self.quiet <= 0:
            self.quiet = WHISPER_GAP
            line = LINES[self.said % len(LINES)]
            if ahead < -0.4 and self.said % 2:
                line = "Behind you"
            elif not world.power and self.said % 3 == 0:
                line = "Lights out"
            self.said += 1
            self.hush(2.2)
            self.audio.whisper(line, close, right, ahead)
            self.caption(f"\u201c{line}\u201d", 1.8)
