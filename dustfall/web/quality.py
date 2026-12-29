"""Matches the resolution to the phone: sharper while frames are smooth, softer when they are slow."""

SLOW = 1 / 42  # Seconds per frame
SMOOTH = 1 / 54
WINDOW = 1.5  # Seconds in each measurement. Two in a row must agree
HICCUPS = 4  # Slowest frames left out of each measurement
WARM_UP = 2  # Seconds ignored after pressing Play, while things load
DOWN = 0.7  # Half as many pixels each time
UP = 0.5  # Added to the ratio each time
LOWEST = 0.9
HIGHEST = 2.5
RETRY = 30  # Seconds to wait after a step down that did not help


class Quality:
    def __init__(self, ratio, apply, screen=HIGHEST):
        self.ratio = ratio  # Drawn pixels per CSS pixel, each way
        self.apply = apply
        self.top = max(ratio, min(HIGHEST, screen))  # Never more than the screen can show
        self.begin()

    def begin(self):
        """Measure afresh, as a phone may have cooled down or been busy last time."""
        self.ceiling = self.top
        self.before = None  # (ratio, frame time) before a step that is being judged
        self.warm_up = WARM_UP
        self.wait = 0
        self.smooth = self.slow = 0  # Measurements in a row
        self.times = []

    def _set(self, ratio):
        self.ratio = ratio
        self.smooth = self.slow = 0
        self.apply(ratio)

    def frame(self, seconds):
        if seconds > 0.25:  # The game was in the background
            return
        if self.warm_up > 0:
            self.warm_up -= seconds
            return
        self.wait = max(0, self.wait - seconds)
        self.times.append(seconds)
        if sum(self.times) < WINDOW:
            return
        steady = sorted(self.times)[:-HICCUPS] or self.times
        average = sum(steady) / len(steady)
        self.times = []
        if self.before and self._undo(average):
            return
        self.smooth = self.smooth + 1 if average < SMOOTH else 0
        self.slow = self.slow + 1 if average > SLOW else 0
        if self.slow >= 2 and self.ratio > LOWEST and not self.wait:
            self.before = (self.ratio, average)
            self._set(max(LOWEST, self.ratio * DOWN))
            self.ceiling = self.ratio  # Or the picture would keep changing
        elif self.smooth >= 2 and self.ratio < self.ceiling:
            self.before = (self.ratio, average)
            self._set(min(self.ceiling, self.ratio + UP))

    def _undo(self, average):
        """Judge the last step, and take it back if it was a bad one."""
        ratio, earlier = self.before
        self.before = None
        if self.ratio > ratio:
            bad = average > SMOOTH
        else:
            # Something else is the limit, such as a battery saver that caps the frame rate
            bad = average > earlier * 0.92
            self.wait = RETRY if bad else 0
        if bad:
            self._set(ratio)
            self.ceiling = ratio
        return bad
