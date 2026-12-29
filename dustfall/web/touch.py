"""On-screen controls for phones and tablets.

The left thumb gets a stick that appears wherever it lands. The right thumb drags
anywhere else to look, and can keep looking while it holds the fire button.
"""

from math import hypot

from .interop import document, element, on, window

DEAD_ZONE = 0.14
SPRINT_AT = 1.3  # Pushed this many times further than the stick's edge
STICK_ZONE = 0.42  # Share of the screen's width


class Touch:
    def __init__(self, look, tap):
        self.look = look  # Called with the pixels a finger has moved
        self.tap = tap  # Called with a button's data-action
        self.layer = element("touch")
        self.stick = element("stick")
        self.knob = element("knob")
        self.aim_button = element("touch-aim")
        self.fingers = {}  # touch id -> [role, x, y]
        self.pulled = False
        self.radius = 1  # Of the stick, in pixels. It is larger on tablets
        self.reset()
        # Handling these ourselves also stops the page from scrolling and zooming
        for name, handler in (("touchstart", self._start), ("touchmove", self._move),
                              ("touchend", self._end), ("touchcancel", self._end)):
            on(self.layer, name, handler, passive=False)
        on(self.layer, "contextmenu", lambda e: e.preventDefault())

    def reset(self):
        self.fingers.clear()
        self.pulled = False
        self._center()
        for button in self.layer.querySelectorAll(".down"):
            button.classList.remove("down")

    def show(self, visible):
        self.layer.hidden = not visible

    def show_aiming(self, aiming):
        self.aim_button.classList.toggle("on", aiming)

    def holding(self, role):
        return any(finger[0] == role for finger in self.fingers.values())

    @property
    def looking(self):
        return self.holding("look") or self.holding("fire")

    def take_pull(self):
        """Whether fire was pressed since the last call, so that quick taps are not lost."""
        pulled, self.pulled = self.pulled, False
        return pulled

    # ---- fingers --------------------------------------------------------

    @staticmethod
    def _changed(e):
        return [e.changedTouches.item(i) for i in range(e.changedTouches.length)]

    def _start(self, e):
        e.preventDefault()
        for touch in self._changed(e):
            x, y = touch.clientX, touch.clientY
            button = touch.target.closest("[data-action]")
            if button:
                role = button.getAttribute("data-action")
                button.classList.add("down")
                self.pulled = self.pulled or role == "fire"
            elif x < window.innerWidth * STICK_ZONE and not self.holding("stick"):
                role = "stick"
                self.origin = (x, y)
                self.radius = self.stick.offsetWidth / 2
                self.stick.style.left, self.stick.style.top = f"{x:.0f}px", f"{y:.0f}px"
                self.stick.classList.add("held")
            else:
                role = "look"
            self.fingers[touch.identifier] = [role, x, y]
            if button and role not in ("fire", "jump"):
                self.tap(role)

    def _move(self, e):
        e.preventDefault()
        for touch in self._changed(e):
            finger = self.fingers.get(touch.identifier)
            if not finger:
                continue
            role, last_x, last_y = finger
            x, y = touch.clientX, touch.clientY
            finger[1:] = x, y
            if role == "stick":
                self._push(x - self.origin[0], y - self.origin[1])
            elif role in ("look", "fire"):
                self.look(x - last_x, y - last_y)

    def _end(self, e):
        e.preventDefault()
        for touch in self._changed(e):
            finger = self.fingers.pop(touch.identifier, None)
            if finger and finger[0] == "stick":
                self._center()
            button = touch.target.closest("[data-action]")
            if button:
                button.classList.remove("down")

    # ---- stick ----------------------------------------------------------

    def _push(self, dx, dy):
        distance = hypot(dx, dy) / self.radius
        if distance < DEAD_ZONE:
            self.forward = self.right = 0
            self.sprint = False
        else:
            strength = min(1, (distance - DEAD_ZONE) / (0.85 - DEAD_ZONE))
            self.right = dx / self.radius / distance * strength
            self.forward = -dy / self.radius / distance * strength
            self.sprint = distance > SPRINT_AT and self.forward > 0.6
        shown = min(1, 1 / distance) if distance else 0
        self.knob.style.transform = f"translate({dx * shown:.0f}px, {dy * shown:.0f}px)"
        self.stick.classList.toggle("sprint", self.sprint)

    def _center(self):
        self.origin = (0, 0)
        self._push(0, 0)
        self.stick.classList.remove("held")
        self.stick.style.left = self.stick.style.top = ""  # Back to its resting place


def touch_first():
    """Is a finger this device's main pointer?"""
    return window.matchMedia("(hover: none) and (pointer: coarse)").matches


def fill_screen():
    """Hide the browser's bars and turn sideways, where the browser lets a page do that (Android)."""
    orientation = getattr(window.screen, "orientation", None)  # Missing on older iPhones
    if document.fullscreenElement or not orientation or not hasattr(orientation, "lock"):
        return
    ignore = lambda _error: None
    try:
        document.documentElement.requestFullscreen().then(
            lambda _done: orientation.lock("landscape").catch(ignore), ignore)
    except Exception:  # Playing in the page works too
        pass
