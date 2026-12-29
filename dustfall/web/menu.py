"""The title, pause and game-over menus, usable with a mouse, a keyboard or a finger."""

from . import logo
from .interop import document, element, on

PAGES = ("main", "controls", "options")


class Menu:
    def __init__(self, on_play, on_restart, on_quit):
        self.root = element("menu")
        self.pages = {name: element(f"page-{name}") for name in PAGES}
        self.page = "main"
        self.last_item = "play"
        logo.draw(element("logo"))
        element("logo").hidden = False
        element("logo-text").hidden = True
        on(element("play"), "click", lambda _e: on_play())
        on(element("restart"), "click", lambda _e: on_restart())
        on(element("quit"), "click", lambda _e: on_quit())
        for name in ("controls", "options"):
            element(name).disabled = False
            on(element(name), "click", lambda _e, name=name: self.open_page(name))
        for button in self.root.querySelectorAll(".back"):
            on(button, "click", lambda _e: self.back())
        for button in self.root.querySelectorAll("button"):
            on(button, "mouseenter", lambda e: self.select(e.currentTarget))
            on(button, "focus", lambda e: self.highlight(e.currentTarget))
        for slider in self.root.querySelectorAll("input"):
            on(slider, "focus", lambda _e: self.highlight(None))

    @property
    def is_open(self):
        return not self.root.hidden

    def show(self, play, text, title="", best=0, running=False, title_scene=False):
        """Open the menu. `running` adds the choices that end the current run."""
        element("menu-title").textContent = title
        element("menu-title").hidden = not title
        element("menu-text").textContent = text
        element("play").textContent = play
        element("play").disabled = False
        element("restart").hidden = not running
        element("quit").hidden = title_scene
        element("best").hidden = not best
        element("best-score").textContent = f"{best:,}"
        self.root.setAttribute("data-mode", "title" if title_scene else "run")
        self.root.hidden = False
        self.last_item = "play"
        self.back()

    def hide(self):
        self.root.hidden = True
        document.activeElement.blur()

    def open_page(self, name):
        self.last_item = name
        self._switch(name)
        self.select(self.items()[0])

    def back(self):
        self._switch("main")
        self.select(element(self.last_item))

    def _switch(self, name):
        self.page = name
        for key, page in self.pages.items():
            page.hidden = key != name

    def select(self, item):
        item.focus()
        if item.tagName == "BUTTON":  # Focus events don't arrive while the window is inactive
            self.highlight(item)

    def highlight(self, button):
        """Light up one button and show its description."""
        for lit in self.root.querySelectorAll(".active"):
            lit.classList.remove("active")
        hint = ""
        if button:
            button.classList.add("active")
            hint = button.getAttribute("data-hint") or ""
        element("item-hint").textContent = hint

    def items(self):
        found = self.pages[self.page].querySelectorAll("button:not([hidden]):not([disabled]), input")
        return [found.item(i) for i in range(found.length)]

    def on_key(self, e):
        if e.code == "Escape":
            if self.page != "main":
                self.back()
        elif e.code in ("ArrowUp", "ArrowDown", "KeyW", "KeyS"):
            e.preventDefault()
            items = self.items()
            ids = [item.isSameNode(document.activeElement) for item in items]
            step = 1 if e.code in ("ArrowDown", "KeyS") else -1
            start = ids.index(True) if True in ids else (-1 if step > 0 else 0)
            self.select(items[(start + step) % len(items)])
