"""Keeps the game smooth on phones by drawing fewer pixels when frames are slow."""

SLOW = 1 / 42  # Seconds per frame
WINDOW = 1.5  # Seconds measured before deciding
STEP = 0.7  # Half as many pixels each time
LOWEST = 0.9
RETRY = 30  # Seconds to wait after a step that did not help


class Quality:
    def __init__(self, ratio, apply):
        self.ratio = ratio  # Drawn pixels per CSS pixel, each way
        self.apply = apply
        self.before = None  # (ratio, frame time) before a step that is being judged
        self.wait = 0
        self._restart()

    def _restart(self):
        self.time = 0
        self.frames = 0

    def _set(self, ratio):
        self.ratio = ratio
        self.apply(ratio)

    def frame(self, seconds):
        if seconds > 0.25:  # The game was in the background
            return
        self.wait = max(0, self.wait - seconds)
        self.time += seconds
        self.frames += 1
        if self.time < WINDOW:
            return
        average = self.time / self.frames
        self._restart()
        if self.before:
            ratio, slower = self.before
            self.before = None
            if average > slower * 0.92:
                # Something else is the limit, such as a battery saver that caps the frame rate
                self._set(ratio)
                self.wait = RETRY
                return
        if average > SLOW and self.ratio > LOWEST and not self.wait:
            self.before = (self.ratio, average)
            self._set(max(LOWEST, self.ratio * STEP))
