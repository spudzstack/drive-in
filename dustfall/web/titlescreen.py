"""The view behind the main menu: the drive-in itself, with some of the crowd wandering up."""

from math import atan, degrees, pi, sin

from .interop import three
from .zombies import ZombieView

# (kind, which look, x, z, direction faced)
CAST = (
    ("walker", 0, 1.5, 8.6, -0.35),
    ("walker", 2, 3.3, 7.0, -0.5),
    ("brute", 0, 5.6, 4.6, -0.6),
    ("walker", 3, -0.4, 6.2, -0.1),
    ("runner", 0, 3.6, -2.6, -0.2),
    ("walker", 1, 6.6, -1.4, -0.5),
)


class TitleScreen:
    def __init__(self, scene, models):
        self.scene = scene
        self.camera = three.PerspectiveCamera.new(50, 1, 0.1, 600)
        self.camera.rotation.order = "YXZ"
        self.time = 0
        self.turn = self.tilt = 0
        self.crowd = []
        for i, (kind, look, x, z, yaw) in enumerate(CAST):
            view = ZombieView(models.zombies[kind][look])
            view.gait, view.stride = 1, i * 1.7
            view.root.position.set(x, 0, z)
            view.root.rotation.y = yaw
            self.crowd.append(view)
        self.shown = False

    def show(self, shown):
        """The crowd is only in the scene while the menu is."""
        if shown == self.shown:
            return
        self.shown = shown
        for view in self.crowd:
            (self.scene.add if shown else self.scene.remove)(view.root)

    def resize(self, aspect):
        self.camera.aspect = aspect
        # Keep the same width of the lot in view on narrow windows
        self.camera.fov = min(78, max(50, degrees(2 * atan(0.95 / aspect))))
        self.camera.updateProjectionMatrix()
        # Keep the view clear of the menu: it is on the left of wide windows and at the top of tall ones
        self.turn = min(0.3, 0.05 + max(0, aspect - 1.8) * 0.5) if aspect > 1 else -0.06
        self.tilt = 0.07 if aspect > 1 else 0.26

    def update(self, dt):
        self.time += dt
        t = self.time
        for i, view in enumerate(self.crowd):
            view.stride = i * 1.7 + sin(t * 0.8 + i * pi / 3) * 0.35  # Swaying on the spot
            view.pose(dt, 0.4)
        self.camera.position.set(0.4 + sin(t * 0.17) * 0.25, 1.35 + sin(t * 0.23) * 0.06, 13)
        self.camera.rotation.set(self.tilt, self.turn + sin(t * 0.13) * 0.012, 0)
