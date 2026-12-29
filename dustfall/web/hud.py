"""Heads-up display and menu text."""

from math import ceil

from .interop import element


class Hud:
    IDS = (
        "hud", "health", "health-bar", "ammo", "reserve", "weapon", "wave", "remaining",
        "score", "crosshair", "hitmarker", "damage", "banner", "feed", "hint", "vignette",
        "boss", "boss-name", "boss-bar",
    )

    def __init__(self):
        self.el = {name: element(name) for name in self.IDS}
        self.shown = {}
        self.touch = False  # Whether hints should name on-screen buttons
        self.timers = {}

    def text(self, name, value):
        """Set text, touching the page only when it has changed."""
        if self.shown.get(name) != value:
            self.shown[name] = value
            self.el[name].textContent = value

    def style(self, name, prop, value):
        if self.shown.get((name, prop)) != value:
            self.shown[name, prop] = value
            self.el[name].style.setProperty(prop, value)

    def flash(self, name, seconds):
        self.style(name, "opacity", "1")
        self.timers[name] = seconds

    def update(self, world, dt):
        for name in list(self.timers):
            self.timers[name] -= dt
            if self.timers[name] <= 0:
                del self.timers[name]
                self.style(name, "opacity", "0")

        health = ceil(world.player.health)
        weapon = world.weapon
        self.text("health", str(health))
        self.style("health-bar", "transform", f"scaleX({health / 100:.2f})")
        self.style("health-bar", "background", "#ff5a3c" if health <= 30 else "#f3e9d8")
        self.text("ammo", str(weapon.ammo))
        self.text("reserve", "∞" if weapon.reserve is None else str(weapon.reserve))
        self.text("weapon", weapon.spec.name)
        self.text("wave", str(world.wave or 1))
        left = "Boss fight" if world.boss else f"{world.remaining} left" if world.remaining else "Get ready"
        self.text("remaining", left)
        self.style("boss", "display", "block" if world.boss else "none")
        if world.boss:
            self.text("boss-name", world.boss.enemy.spec.name)
            self.style("boss-bar", "transform", f"scaleX({world.boss.share:.3f})")
            self.style("boss-bar", "background", "#ffc53a" if world.boss.exposed else "#d3141c")
        self.text("score", f"{world.score:,}")

        hint = ""
        if world.reload_timer > 0:
            hint = "Reloading"
        elif weapon.ammo == 0 and weapon.reserve == 0:
            hint = "Out of ammo. Tap Swap" if self.touch else "Out of ammo. Press 1 for the pistol"
        elif weapon.ammo <= weapon.spec.magazine * 0.25 and weapon.reserve != 0:
            hint = "Tap Reload" if self.touch else "Press R to reload"
        self.text("hint", hint)
        gap = 5 + world.spread() * 420
        self.style("crosshair", "opacity", f"{max(0, 1 - world.sights * 1.6):.1f}")
        self.style("crosshair", "--gap", f"{gap:.0f}px")

    def hit(self, killed, head):
        color = "#ff5a3c" if killed else "#ffd36b" if head else "#ffffff"
        self.style("hitmarker", "color", color)
        self.flash("hitmarker", 0.18 if killed else 0.1)

    def hurt(self, angle):
        self.style("damage", "transform", f"rotate({angle:.2f}rad)")
        self.flash("damage", 0.7)
        self.flash("vignette", 0.15)

    def banner(self, text, seconds=2):
        self.text("banner", text)
        self.flash("banner", seconds)

    def feed(self, text, seconds=1.3):
        self.text("feed", text)
        self.flash("feed", seconds)
