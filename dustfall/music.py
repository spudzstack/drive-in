"""The drive-in's music, written for this game: what the jukebox and the films play.

A note is (beat, length in beats, pitch, instrument, loudness). Pitches are MIDI numbers,
where 69 is the A above middle C. `web/radio.py` turns them into sound.
"""

from dataclasses import dataclass

SWING = 2 / 3  # Where the second half of a beat falls


@dataclass(frozen=True)
class Tune:
    name: str
    tempo: float  # beats per minute
    beats: int
    notes: tuple

    @property
    def seconds(self):
        return self.beats * 60 / self.tempo


def _phrase(notes, bar, line, instrument, loudness, shift=0):
    for beat, length, pitch in line:
        notes.append((bar * 4 + beat, length, pitch + shift, instrument, loudness))


def _chord(notes, beat, length, pitches, instrument, loudness):
    for pitch in pitches:
        notes.append((beat, length, pitch, instrument, loudness))


def graveyard_shuffle():
    """A twelve-bar boogie in A: saxophone first, then guitar."""
    notes = []
    roots = [0, 0, 0, 0, 5, 5, 0, 0, 7, 5, 0, 7]
    walk = ([0, 4, 7, 9], [10, 9, 7, 4])
    sax = (
        [(0, 0.6, 69), (SWING, 0.3, 72), (1, 0.6, 73), (1 + SWING, 1.1, 76), (3, 0.5, 78), (3 + SWING, 0.3, 76)],
        [(0, 0.9, 73), (1 + SWING, 0.3, 69), (2, 1.4, 69)],
        [(0, 0.3, 81), (SWING, 0.3, 81), (1 + SWING, 0.3, 79), (2, 0.6, 76), (2 + SWING, 1, 78)],
        [(0, 0.6, 76), (1, 0.6, 73), (1 + SWING, 1.6, 69)],
    )
    guitar = (
        [(b + o, 0.25, p) for b, p in ((0, 81), (1, 81), (2, 79), (3, 76)) for o in (0, SWING)],
        [(0, 0.3, 78), (SWING, 0.3, 76), (1, 0.3, 73), (1 + SWING, 0.3, 72), (2, 1.2, 69)],
        [(0, 0.8, 88), (1, 0.3, 85), (1 + SWING, 0.8, 85), (3, 0.3, 81), (3 + SWING, 0.3, 79)],
        [(0, 0.3, 78), (SWING, 0.3, 79), (1, 0.3, 78), (1 + SWING, 0.3, 76), (2, 0.5, 73), (3, 0.6, 69)],
    )
    for chorus, (lead, instrument) in enumerate(((sax, "sax"), (guitar, "guitar"))):
        for i, root in enumerate(roots):
            bar = chorus * 12 + i
            for beat in range(4):
                step = walk[i % 2][beat]
                notes.append((bar * 4 + beat, 0.85, 45 + root + step - (12 if root > 4 else 0), "bass", 0.8))
                _chord(notes, bar * 4 + beat + SWING, 0.22, [57 + root + n for n in (4, 7, 10)], "piano", 0.34)
                notes.append((bar * 4 + beat, 0.1, 0, "hat", 0.5))
                if beat % 2:
                    notes.append((bar * 4 + beat, 0.2, 0, "snare", 0.7))
                    notes.append((bar * 4 + beat + SWING, 0.1, 0, "hat", 0.35))
                else:
                    notes.append((bar * 4 + beat, 0.2, 0, "kick", 0.8))
            # Follow the chord, but keep the blue third over the fourth
            line = [(b, n, p - 1 if root == 5 and (p - 69) % 12 == 4 else p) for b, n, p in lead[i % 4]]
            _phrase(notes, bar, line, instrument, 0.6, {0: 0, 5: 5, 7: -5}[root])
    return Tune("Graveyard Shuffle", 164, 96, tuple(notes))


def till_death():
    """A slow dance in C, in triplets."""
    notes = []
    chords = [(48, (60, 64, 67)), (45, (60, 64, 69)), (41, (60, 65, 69)), (43, (59, 62, 67))]
    melody = (
        [(0, 1.5, 76), (1 + SWING, 0.33, 74), (2, 1.9, 72)],
        [(0, 1.5, 72), (2, 0.6, 69), (2 + SWING, 1.2, 72)],
        [(0, 1.5, 77), (1 + SWING, 0.33, 76), (2, 1.9, 74)],
        [(0, 0.9, 71), (1, 0.6, 74), (2, 1.8, 79)],
        [(0, 1.9, 79), (2.33, 0.6, 76), (3, 0.9, 72)],
        [(0, 1.5, 76), (2, 1.8, 69)],
        [(0, 0.9, 69), (1, 0.9, 72), (2, 0.9, 74), (3, 0.9, 72)],
        [(0, 2.6, 71), (3, 0.9, 74)],
    )
    for bar in range(16):
        bass, chord = chords[bar % 4]
        for beat in range(4):
            for third in range(3):
                _chord(notes, bar * 4 + beat + third / 3, 0.28, chord, "piano", 0.26 if third else 0.34)
            notes.append((bar * 4 + beat, 0.1, 0, "hat", 0.3))
            notes.append((bar * 4 + beat, 0.2, 0, "snare" if beat % 2 else "kick", 0.4))
        notes.append((bar * 4, 1.8, bass, "bass", 0.8))
        notes.append((bar * 4 + 2, 1.5, bass + (7 if bar % 2 else 0), "bass", 0.7))
        _chord(notes, bar * 4, 3.9, chord, "voices", 0.2)
        if bar < 8:
            _phrase(notes, bar, melody[bar], "voices", 0.55)
        else:
            _phrase(notes, bar, melody[bar - 8], "sax", 0.45)
    return Tune("Till Death Do Us Start", 76, 64, tuple(notes))


def lake_of_the_dead():
    """Fast surf guitar in E minor, for the swimmers."""
    notes = []
    chords = {"Em": (40, (59, 64, 67)), "Am": (45, (57, 60, 64)), "C": (48, (60, 64, 67)), "B": (47, (59, 63, 66))}
    order = "Em Em Am Em C B Em B".split()
    riff = ([76, 76, 79, 78, 76, 74, 71, 71], [74, 74, 76, 74, 71, 69, 67, 67], [72, 72, 76, 81, 79, 76, 72, 72], [71, 74, 76, 76, 79, 83, 83, 79],
            [84, 84, 83, 79, 76, 76, 79, 76], [75, 75, 78, 83, 81, 78, 75, 75], [76, 79, 83, 88, 86, 83, 79, 78], [75, 75, 75, 78, 78, 78, 83, 83])
    for bar in range(24):
        bass, chord = chords[order[bar % 8]]
        for half in range(8):
            beat = bar * 4 + half / 2
            notes.append((beat, 0.4, bass + (12 if half in (3, 7) else 0), "bass", 0.65))
            notes.append((beat, 0.08, 0, "hat", 0.45))
            pitch = riff[bar % 8][half] - (12 if 8 <= bar < 16 else 0)
            for quarter in (0, 0.25):  # Picked twice, down and up
                notes.append((beat + quarter, 0.22, pitch, "guitar", 0.55 if quarter == 0 else 0.4))
        for beat, drum in ((0, "kick"), (1, "snare"), (1.5, "snare"), (2, "kick"), (2.5, "kick"), (3, "snare")):
            notes.append((bar * 4 + beat, 0.2, 0, drum, 0.7))
        _chord(notes, bar * 4 + 1, 0.3, chord, "organ", 0.2)
        _chord(notes, bar * 4 + 3, 0.3, chord, "organ", 0.2)
    return Tune("Lake of the Dead", 172, 96, tuple(notes))


# ---- the films. Each lasts exactly as long as its picture: eight seconds ------

def _rising_ghoul():
    notes = [(0, 1.9, 69, "theremin", 0.6), (2, 0.9, 72, "theremin", 0.6), (3, 1.9, 75, "theremin", 0.65), (5, 2.8, 68, "theremin", 0.6)]
    for beat, chord in ((0, (45, 51, 57)), (2, (44, 50, 56)), (4, (45, 51, 60)), (6, (44, 53, 56))):
        _chord(notes, beat, 1.9, chord, "organ", 0.34)
    for i in range(16):
        notes.append((i / 2, 0.4, 33 if i % 4 else 28, "timpani", 0.35 + 0.03 * i))
    return Tune("The Rising Ghoul", 60, 8, tuple(notes))


def _title_card():
    notes = []
    for beat, length, chord in ((0, 1.2, (50, 57, 62, 65)), (1.5, 0.4, (50, 57, 62, 65)), (2, 1.8, (48, 55, 60, 64)),
                                (4, 1.2, (46, 53, 58, 62)), (5.5, 0.4, (46, 53, 58, 62)), (6, 3, (45, 52, 57, 61)),
                                (9.5, 0.4, (45, 52, 57, 61)), (10, 5.5, (38, 50, 57, 62, 66))):
        _chord(notes, beat, length, chord, "brass", 0.34)
        notes.append((beat, 0.5, chord[0] - 12, "timpani", 0.7))
    notes += [(9 + i / 8, 0.1, 0, "snare", 0.15 + 0.05 * i) for i in range(8)]
    notes += [(b, n, p, "theremin", 0.35) for b, n, p in ((10, 1.9, 74), (12, 2.9, 78))]
    return Tune("Main Title", 120, 16, tuple(notes))


def _snack_bar():
    notes = []
    line = [(0, 0.4, 79), (0.5, 0.4, 76), (1, 0.4, 79), (1.5, 0.4, 76), (2, 0.9, 72), (3, 0.9, 67),
            (4, 0.4, 77), (4.5, 0.4, 74), (5, 0.4, 77), (5.5, 0.4, 74), (6, 1.8, 71),
            (8, 0.4, 74), (8.5, 0.4, 71), (9, 0.4, 74), (9.5, 0.4, 77), (10, 0.9, 76), (11, 0.9, 72),
            (12, 0.4, 71), (12.5, 0.4, 72), (13, 0.4, 73), (13.5, 0.4, 74), (14, 0.4, 72), (15, 0.6, 60)]
    _phrase(notes, 0, line, "whistle", 0.5)
    for bar, (bass, chord) in enumerate(((48, (64, 67, 72)), (43, (62, 65, 71)), (43, (62, 65, 71)), (48, (64, 67, 72)))):
        for beat in range(4):
            if beat % 2:
                _chord(notes, bar * 4 + beat, 0.3, chord, "organ", 0.22)
                notes.append((bar * 4 + beat, 0.1, 0, "hat", 0.4))
            else:
                notes.append((bar * 4 + beat, 0.6, bass - (5 if beat and bass == 48 else 0), "bass", 0.7))
    return Tune("The Snack Bar Is Hungry", 120, 16, tuple(notes))


def _boss():
    """A heartbeat under sour organ notes. It leaves room to hear footsteps and whispers."""
    notes = []
    for bar in range(4):
        for beat in (0, 0.4, 2, 2.4):
            notes.append((bar * 4 + beat, 0.5, 33, "timpani", 0.8 if beat in (0, 2) else 0.5))
        low = (40, 41, 40, 39)[bar]
        _chord(notes, bar * 4, 3.9, (low, low + 6, low + 13), "organ", 0.24)
    return Tune("No Refunds", 96, 16, tuple(notes))


JUKEBOX = (graveyard_shuffle(), till_death(), lake_of_the_dead())
FILMS = (_rising_ghoul(), _title_card(), _snack_bar())  # In the order of the pictures
BOSS = _boss()
