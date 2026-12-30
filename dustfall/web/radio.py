"""Music and background sound that come from places in the drive-in.

Every tune is turned into a recording once, soon after the game loads. After that the browser
only has to play it back, which costs next to nothing.
"""

import asyncio
import random
from array import array
from math import cos, exp, hypot, pi, sin

from .. import arena
from ..music import BOSS, FILMS, JUKEBOX
from .drivein import FILM_TIME
from .interop import window

RATE = 22050
TAIL = 0.6  # seconds for the last notes to die away
UPDATE = 0.08  # seconds between changes of position


def _place(kind):
    return next((x, z) for k, x, z, *_ in arena.PROPS if k == kind)


SPEAKERS = [(x + 1.35, z - 0.3) for kind, x, z, w, d, _h in arena.PROPS if kind in ("car", "rod") and d > w]
SCREEN = (0, -28)


def hear(ear, yaw, spot):
    """(distance, left -1 to right 1) of a spot from where the listener stands."""
    dx, dz = spot[0] - ear[0], spot[1] - ear[1]
    dist = hypot(dx, dz)
    # Something close by is heard with both ears
    return dist, (cos(yaw) * dx - sin(yaw) * dz) / max(dist, 1.5)


def mix(ear, yaw):
    """How loud each place is, and from which side: {name: (loudness, side)}."""
    juke, juke_side = hear(ear, yaw, _place("jukebox"))
    screen, screen_side = hear(ear, yaw, SCREEN)
    pole, pole_side = min(hear(ear, yaw, s) for s in SPEAKERS)
    neon, neon_side = hear(ear, yaw, _place("pylon"))
    far, near = 0.42 / (1 + (screen / 24) ** 2), 0.55 / (1 + (pole / 3.5) ** 2)
    return {
        "jukebox": (0.95 / (1 + (juke / 5) ** 2), juke_side),
        "movie": (far + near, (far * screen_side + near * pole_side) / (far + near)),
        "neon": (0.3 / (1 + (neon / 3) ** 2), neon_side),
    }


# ---- making the recordings ----------------------------------------------

class Band:
    """Plays notes into an offline recording."""

    def __init__(self, seconds):
        self.ctx = window.OfflineAudioContext.new(1, int(RATE * seconds), RATE)
        self.out = self.ctx.createDynamicsCompressor()
        self.out.threshold.value = -14
        self.out.connect(self.ctx.destination)
        self.noise = self.ctx.createBuffer(1, RATE, RATE)
        self.noise.getChannelData(0).assign(array("f", (random.uniform(-1, 1) for _ in range(RATE))))
        self.filters = {}

    def _filter(self, name, kind, frequency, q=0.7):
        """One filter for each instrument, shared by all its notes."""
        if name not in self.filters:
            f = self.ctx.createBiquadFilter()
            f.type, f.frequency.value, f.Q.value = kind, frequency, q
            f.connect(self.out)
            self.filters[name] = f
        return self.filters[name]

    def _shape(self, start, length, loud, attack, hold, out):
        """Rises in `attack` seconds, sinks to `hold` of its loudness, then stops."""
        gain = self.ctx.createGain()
        level = gain.gain
        level.setValueAtTime(0, start)
        level.linearRampToValueAtTime(loud, start + attack)
        level.exponentialRampToValueAtTime(max(0.0005, loud * hold), start + max(attack + 0.01, length))
        level.linearRampToValueAtTime(0, start + length + 0.05)
        gain.connect(out)
        return gain

    def _osc(self, shape, frequency, start, length, out, detune=0):
        osc = self.ctx.createOscillator()
        osc.type = shape
        osc.frequency.value = frequency
        osc.detune.value = detune
        osc.connect(out)
        osc.start(start)
        osc.stop(start + length + 0.06)
        return osc

    def _wobble(self, osc, start, length, cents, speed):
        depth = self.ctx.createGain()
        depth.gain.setValueAtTime(0, start)
        depth.gain.linearRampToValueAtTime(cents, start + min(0.35, length))
        depth.connect(osc.detune)
        self._osc("sine", speed, start, length, depth)

    def _drum(self, start, length, loud, name, kind, frequency):
        source = self.ctx.createBufferSource()
        source.buffer = self.noise
        source.connect(self._shape(start, length, loud, 0.002, 0.01, self._filter(name, kind, frequency)))
        source.start(start, random.random() * 0.6, length + 0.05)

    def play(self, start, length, pitch, instrument, loud, before=None):
        f = 440 * 2 ** ((pitch - 69) / 12)
        shape, osc = self._shape, self._osc
        if instrument == "bass":
            out = shape(start, length, loud * 0.5, 0.008, 0.25, self._filter("bass", "lowpass", 900))
            osc("triangle", f, start, length, out)
            osc("sawtooth", f, start, length, shape(start, length * 0.5, loud * 0.12, 0.004, 0.05, self._filter("bass", "lowpass", 900)))
        elif instrument == "piano":
            out = shape(start, length, loud * 0.3, 0.004, 0.2, self._filter("piano", "lowpass", 2600))
            osc("triangle", f, start, length, out)
            osc("square", f, start, length, shape(start, length, loud * 0.07, 0.004, 0.1, self._filter("piano", "lowpass", 2600)), 6)
        elif instrument == "sax":
            tone = osc("sawtooth", f, start, length, shape(start, length, loud * 0.32, 0.035, 0.7, self._filter("sax", "lowpass", 1700, 2)))
            self._wobble(tone, start, length, 22, 5.4)
        elif instrument == "guitar":
            out = shape(start, length + 0.08, loud * 0.3, 0.003, 0.12, self._filter("guitar", "lowpass", 3000, 1.5))
            osc("sawtooth", f, start, length + 0.08, out)
            osc("square", f, start, length + 0.08, out, 9)
        elif instrument == "organ":
            out = shape(start, length, loud * 0.3, 0.03, 0.8, self._filter("organ", "lowpass", 2400))
            for shift, form in ((0, "triangle"), (1200, "sine"), (1902, "sine")):
                self._wobble(osc(form, f, start, length, out, shift), start, length, 9, 6.6)
        elif instrument == "voices":
            for detune in (-9, 8):
                tone = osc("triangle", f, start, length, shape(start, length, loud * 0.26, 0.09, 0.75, self._filter("voices", "lowpass", 1300, 1.2)), detune)
                self._wobble(tone, start, length, 16, 5)
        elif instrument == "theremin":
            tone = osc("sine", f, start, length, shape(start, length, loud * 0.42, 0.12, 0.8, self._filter("theremin", "lowpass", 5000)))
            if before:  # Slides from the last note
                tone.frequency.setValueAtTime(440 * 2 ** ((before - 69) / 12), start)
                tone.frequency.exponentialRampToValueAtTime(f, start + min(0.3, length * 0.4))
            self._wobble(tone, start, length, 45, 6.2)
        elif instrument == "whistle":
            out = shape(start, length, loud * 0.4, 0.015, 0.5, self._filter("whistle", "lowpass", 4000))
            osc("triangle", f, start, length, out)
            osc("sine", f * 2, start, length, out)
        elif instrument == "brass":
            for detune in (-6, 7):
                osc("sawtooth", f, start, length, shape(start, length, loud * 0.2, 0.03, 0.5, self._filter("brass", "lowpass", 1900, 1)), detune)
        elif instrument in ("timpani", "kick"):
            low = f if instrument == "timpani" else 52
            boom = osc("sine", low, start, max(length, 0.25), shape(start, max(length, 0.25), loud * 0.8, 0.003, 0.02, self.out))
            boom.frequency.setValueAtTime(low * 1.9, start)
            boom.frequency.exponentialRampToValueAtTime(low, start + 0.07)
        elif instrument == "snare":
            self._drum(start, 0.14, loud * 0.5, "snare", "bandpass", 1900)
        elif instrument == "hat":
            self._drum(start, 0.05, loud * 0.28, "hat", "highpass", 6500)

    async def record(self):
        return await self.ctx.startRendering()


async def _rest():
    """Let the game draw a frame, so that making recordings never causes a stutter."""
    await asyncio.sleep(0.012)


async def record_tune(tune):
    band = Band(tune.seconds + TAIL)
    beat = 60 / tune.tempo
    last = None
    for i, (at, length, pitch, instrument, loud) in enumerate(sorted(tune.notes)):
        band.play(at * beat, length * beat, pitch, instrument, loud, last)
        if instrument == "theremin":
            last = pitch
        if i % 12 == 11:
            await _rest()
    return await band.record()


async def record_night():
    """Fires a long way off, crackling, with crickets in the grass."""
    seconds = 12
    band = Band(seconds)
    ctx = band.ctx
    for kind, frequency, loud in (("lowpass", 170, 0.55), ("bandpass", 420, 0.1)):
        wind = ctx.createBufferSource()
        wind.buffer, wind.loop = band.noise, True
        level = ctx.createGain()
        level.gain.value = loud
        for i in range(7):  # Comes and goes, ending as it began so that it can loop
            level.gain.linearRampToValueAtTime(loud * (1 if i in (0, 6) else random.uniform(0.6, 1.5)), i * 2)
        wind.connect(level)
        level.connect(band._filter(f"wind{frequency}", kind, frequency))
        wind.start()
    for i in range(60):
        band._drum(random.uniform(0, seconds - 0.2), random.uniform(0.01, 0.04), random.uniform(0.05, 0.4), "crackle", "bandpass", 2600)
    await _rest()
    for chirp in range(9):
        start = 0.4 + chirp * 1.27
        for pulse in range(4):
            band._osc("sine", 4350, start + pulse * 0.055, 0.03, band._shape(start + pulse * 0.055, 0.03, 0.022, 0.006, 0.5, band.out))
        await _rest()
    return await band.record()


async def record_neon():
    band = Band(2)
    for frequency, loud in ((120, 0.3), (240, 0.18), (600, 0.05), (1200, 0.03)):
        gain = band.ctx.createGain()
        gain.gain.value = loud
        gain.connect(band.out)
        osc = band.ctx.createOscillator()
        osc.type, osc.frequency.value = "sawtooth", frequency
        osc.connect(gain)
        osc.start()
    return await band.record()


# ---- playing them -------------------------------------------------------

class Channel:
    """One place that sound comes from."""

    def __init__(self, ctx, out, tone, thin=0):
        self.ctx = ctx
        self.tone = ctx.createBiquadFilter()
        self.tone.type, self.tone.frequency.value = "lowpass", tone
        self.pan = ctx.createStereoPanner()
        self.level = ctx.createGain()
        self.level.gain.value = 0
        self.tone.connect(self.pan)
        self.pan.connect(self.level)
        self.level.connect(out)
        self.input = self.tone
        if thin:  # A small speaker has no bass
            self.input = ctx.createBiquadFilter()
            self.input.type, self.input.frequency.value = "highpass", thin
            self.input.connect(self.tone)
        self.source = None
        self.fade = None

    def start(self, recording, loop=False, offset=0, length=None):
        self.stop()
        self.fade = self.ctx.createGain()
        self.fade.connect(self.input)
        self.source = self.ctx.createBufferSource()
        self.source.buffer = recording
        self.source.loop = loop
        if loop and length:
            self.source.loopEnd = length
        self.source.connect(self.fade)
        self.source.start(0, offset)

    def stop(self, slow=False):
        """Fades out, or runs down like a record whose power has gone."""
        if not self.source:
            return
        now, seconds = self.ctx.currentTime, 1.3 if slow else 0.12
        if slow:
            self.source.playbackRate.setValueAtTime(1, now)
            self.source.playbackRate.linearRampToValueAtTime(0.05, now + seconds)
        self.fade.gain.setValueAtTime(1, now)
        self.fade.gain.linearRampToValueAtTime(0, now + seconds)
        self.source.stop(now + seconds)
        self.source = None

    def move(self, loud, side, tone=None):
        now = self.ctx.currentTime
        self.level.gain.setTargetAtTime(loud, now, 0.08)
        self.pan.pan.setTargetAtTime(max(-1, min(1, side)) * 0.8, now, 0.08)
        if tone:
            self.tone.frequency.setTargetAtTime(tone, now, 0.1)


class Radio:
    def __init__(self, audio, volume):
        self.audio = audio
        self.volume = volume
        self.recordings = {}
        self.channels = None
        self.song = random.randrange(len(JUKEBOX))
        self.song_ends = 0
        self.showing = None  # Which film the speakers are playing
        self.powered = True
        self.wait = 0
        self.quiet_until = 0
        self.task = asyncio.ensure_future(self._record())

    async def _record(self):
        await asyncio.sleep(0.6)  # Let the menu appear first
        for i, tune in enumerate(FILMS):
            self.recordings["film", i] = await record_tune(tune)
        self.recordings["night"] = await record_night()
        self.recordings["neon"] = await record_neon()
        order = [(self.song + i) % len(JUKEBOX) for i in range(len(JUKEBOX))]
        for i in order[:1]:
            self.recordings["song", i] = await record_tune(JUKEBOX[i])
        self.recordings["boss"] = await record_tune(BOSS)
        for i in order[1:]:
            self.recordings["song", i] = await record_tune(JUKEBOX[i])

    def set_volume(self, volume):
        self.volume = volume
        if self.channels:
            self.music.gain.value = volume

    def _connect(self):
        ctx = self.audio.ctx
        self.music = ctx.createGain()
        self.music.gain.value = self.volume
        self.muffle = ctx.createBiquadFilter()
        self.muffle.type, self.muffle.frequency.value = "lowpass", 12000
        self.duck = ctx.createGain()
        self.muffle.connect(self.duck)
        self.duck.connect(self.music)
        self.music.connect(self.audio.master)
        self.channels = {
            "jukebox": Channel(ctx, self.muffle, 6000, 90),
            "movie": Channel(ctx, self.muffle, 3600, 260),
            "neon": Channel(ctx, self.muffle, 2500),
            "night": Channel(ctx, self.muffle, 8000),
        }

    def hush(self, seconds):
        """Turn down for a moment, so that something else can be heard."""
        if self.channels:
            now = self.audio.ctx.currentTime
            self.quiet_until = now + seconds
            self.duck.gain.setTargetAtTime(0.25, now, 0.06)

    def shot_at(self, spots):
        """A bullet in the jukebox changes the record."""
        x, z = _place("jukebox")
        if self.channels and self.channels["jukebox"].source and any(abs(a - x) < 0.75 and abs(c - z) < 0.85 and b < 2.2 for a, b, c in spots):
            self.channels["jukebox"].stop()
            self.song_ends = self.audio.ctx.currentTime + 0.5
            self.audio.scratch()

    def update(self, dt, ear, yaw, film_time, power, boss, paused):
        """Match the game. `film_time` is how long the films have been running."""
        if not self.audio.ctx:
            return
        if not self.channels:
            self._connect()
        self.wait -= dt
        if self.wait > 0 and power == self.powered:
            return
        self.wait = UPDATE
        now, have, ch = self.audio.ctx.currentTime, self.recordings, self.channels
        if self.quiet_until and now > self.quiet_until:
            self.quiet_until = 0
            self.duck.gain.setTargetAtTime(1, now, 0.4)
        self.muffle.frequency.setTargetAtTime(500 if paused else 12000, now, 0.1)

        for name in ("night", "neon"):
            if name in have and not ch[name].source:
                ch[name].start(have[name], loop=True)
        self._play_jukebox(now, power and not boss, slow=not power)
        self._play_film(film_time, power, boss, paused)
        self.powered = power

        places = mix(ear, yaw)
        loud, side = places["jukebox"]
        ch["jukebox"].move(loud, side, 700 + 7000 * exp(-(1 / loud - 1.05) / 9))  # Duller from far off
        loud, side = places["movie"]
        ch["movie"].move(loud * (0.8 if boss == "usher" else 1), side)
        loud, side = places["neon"]
        ch["neon"].move(loud * 0.35 if power else 0, side)
        ch["night"].move(0.5, 0)

    def _play_jukebox(self, now, on, slow):
        box = self.channels["jukebox"]
        if not on:
            box.stop(slow)
            self.song_ends = 0
            return
        if now < self.song_ends:
            return
        ready = [i for i in range(len(JUKEBOX)) if ("song", i) in self.recordings]
        if not ready:
            return
        later = [i for i in ready if i > self.song]
        if self.song_ends:  # Something has played already, so go on to the next
            self.song = later[0] if later else ready[0]
        elif self.song not in ready:
            self.song = ready[0]
        box.start(self.recordings["song", self.song])
        self.song_ends = now + JUKEBOX[self.song].seconds + 1.5

    def _play_film(self, film_time, power, boss, paused):
        speaker = self.channels["movie"]
        reel = int(film_time / FILM_TIME)
        wanted = None if paused or not power else ("boss",) if boss else ("film", reel % len(FILMS), reel)
        if wanted == self.showing:
            return
        recording = wanted and self.recordings.get("boss" if boss else wanted[:2])
        if wanted and not recording:
            return
        speaker.stop(slow=not power)
        self.showing = wanted
        if boss and wanted:
            speaker.start(recording, loop=True, length=BOSS.seconds)
        elif wanted:
            speaker.start(recording, offset=film_time % FILM_TIME)
