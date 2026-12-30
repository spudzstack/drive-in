"""Every sound is synthesised, so the game ships no audio files."""

import random
from array import array

from .interop import window

# Whispered speech sounds: (seconds, breath through the mouth, hiss, the mouth's two resonances)
SOUNDS = {
    "ee": (0.17, 1, 0, 300, 2300), "ay": (0.18, 1, 0, 480, 1950), "ah": (0.17, 1, 0, 760, 1250),
    "oo": (0.2, 1, 0, 340, 900), "ih": (0.12, 1, 0, 400, 2000), "er": (0.17, 1, 0, 480, 1350),
    "n": (0.1, 0.35, 0, 280, 1500), "h": (0.08, 0.5, 0.1, 600, 1500),
    "s": (0.17, 0, 1, 400, 2000), "sh": (0.3, 0.2, 0.75, 400, 1900),
    "-": (0.05, 0, 0, 400, 1600), "t": (0.04, 0.1, 0.8, 400, 1900), "k": (0.04, 0.8, 0.2, 400, 1700),
}
WHISPERS = {
    "Take your seat": "- t ay - k ee er s ee - t",
    "Sit down": "s ih - t - ah oo n",
    "Shhh": "sh sh sh sh",
    "I see you": "ah ih s ee - ee oo",
    "Behind you": "- ee h ah ih n - ee oo",
    "Lights out": "n ah ih - t s ah oo - t",
}


class Audio:
    def __init__(self, volume):
        self.volume = volume
        self.ctx = None

    def unlock(self):
        """Browsers only allow sound after a click, so call this from one."""
        if self.ctx is None:
            self.ctx = window.AudioContext.new()
            self.master = self.ctx.createGain()
            self.master.connect(self.ctx.destination)
            length = 22050
            self.noise_buffer = self.ctx.createBuffer(1, length, length)
            samples = array("f", (random.uniform(-1, 1) for _ in range(length)))
            self.noise_buffer.getChannelData(0).assign(samples)
            self.set_volume(self.volume)
        self.ctx.resume()

    def set_volume(self, volume):
        self.volume = volume
        if self.ctx:
            self.master.gain.value = volume

    def sleep(self, asleep):
        """Silence everything while the page is hidden."""
        if self.ctx:
            self.ctx.suspend() if asleep else self.ctx.resume()

    def _envelope(self, gain, duration):
        node = self.ctx.createGain()
        now = self.ctx.currentTime
        node.gain.setValueAtTime(gain, now)
        node.gain.exponentialRampToValueAtTime(0.001, now + duration)
        node.connect(self.master)
        return node

    def _placed(self, right, ahead):
        """A way into the mix that sounds as if it comes from a direction. Behind is duller."""
        pan = self.ctx.createStereoPanner()
        pan.pan.value = max(-1, min(1, right)) * 0.9
        muffle = self.ctx.createBiquadFilter()
        muffle.type = "lowpass"
        muffle.frequency.value = 9000 if ahead > 0 else 9000 - 5500 * -ahead
        muffle.connect(pan)
        pan.connect(self.master)
        return muffle

    def footstep(self, close, right, ahead, drag, heavy=False):
        """A shoe on concrete, a bare foot being dragged, or the tread of a giant."""
        if not self.ctx:
            return
        now, out = self.ctx.currentTime, self._placed(right, ahead)
        level = 0.06 + 0.6 * close ** 1.6

        def fade(gain, attack, length):
            node = self.ctx.createGain()
            node.gain.setValueAtTime(0.0001, now)
            node.gain.linearRampToValueAtTime(gain, now + attack)
            node.gain.exponentialRampToValueAtTime(0.0005, now + length)
            node.connect(out)
            return node

        if not drag:
            thud = self.ctx.createOscillator()
            thud.type = "sine"
            deep, length = (0.6, 0.34) if heavy else (1, 0.16)
            thud.frequency.setValueAtTime(random.uniform(105, 125) * deep, now)
            thud.frequency.exponentialRampToValueAtTime(48 * deep, now + length * 0.75)
            thud.connect(fade(level * (1.3 if heavy else 1), 0.004, length))
            thud.start()
            thud.stop(now + length + 0.01)
        length = 0.24 if drag else 0.07
        scuff = self.ctx.createBufferSource()
        scuff.buffer = self.noise_buffer
        band = self.ctx.createBiquadFilter()
        band.type = "bandpass"
        band.Q.value = 0.8
        band.frequency.setValueAtTime(1500 if drag else 2200, now)
        band.frequency.linearRampToValueAtTime(800 if drag else 1600, now + length)
        scuff.connect(band)
        band.connect(fade(level * (1.5 if drag else 0.9), 0.07 if drag else 0.003, length))
        scuff.start(0, random.random() * 0.6, length)

    def whisper(self, line, close, right, ahead):
        """Breath shaped into words: noise through a mouth that keeps changing shape."""
        if not self.ctx:
            return
        now, out = self.ctx.currentTime, self._placed(right, ahead)
        level = 0.35 + 0.65 * close
        source = self.ctx.createBufferSource()
        source.buffer = self.noise_buffer
        source.loop = True

        def path(kind, frequency, q):
            band = self.ctx.createBiquadFilter()
            band.type, band.Q.value = kind, q
            band.frequency.value = frequency
            gain = self.ctx.createGain()
            gain.gain.setValueAtTime(0, now)
            source.connect(band)
            band.connect(gain)
            gain.connect(out)
            return band.frequency, gain.gain

        low, low_gain = path("bandpass", 400, 6)
        high, high_gain = path("bandpass", 1800, 9)
        _hiss, hiss_gain = path("highpass", 4200, 0.7)
        t = now + 0.02
        for sound in WHISPERS[line].split():
            length, breath, hiss, first, second = SOUNDS[sound]
            length *= 1.35  # Slow and deliberate
            ready = t + min(0.035, length * 0.4)
            low.linearRampToValueAtTime(first, ready)
            high.linearRampToValueAtTime(second, ready)
            for gain, value in ((low_gain, breath * 1.3), (high_gain, breath * 2.0), (hiss_gain, hiss * 0.5)):
                gain.linearRampToValueAtTime(value * level, ready)
                gain.setValueAtTime(value * level, t + length)
            t += length
        for gain in (low_gain, high_gain, hiss_gain):
            gain.linearRampToValueAtTime(0, t + 0.15)
        source.start()
        source.stop(t + 0.2)

    def _noise(self, duration, gain, cutoff):
        if not self.ctx:
            return
        now = self.ctx.currentTime
        source = self.ctx.createBufferSource()
        source.buffer = self.noise_buffer
        low_pass = self.ctx.createBiquadFilter()
        low_pass.type = "lowpass"
        low_pass.frequency.setValueAtTime(cutoff, now)
        low_pass.frequency.exponentialRampToValueAtTime(cutoff * 0.2, now + duration)
        source.connect(low_pass)
        low_pass.connect(self._envelope(gain, duration))
        source.start(0, random.random() * 0.4, duration)

    def _tone(self, start, end, duration, gain, shape="square"):
        if not self.ctx:
            return
        now = self.ctx.currentTime
        osc = self.ctx.createOscillator()
        osc.type = shape
        osc.frequency.setValueAtTime(start, now)
        osc.frequency.exponentialRampToValueAtTime(end, now + duration)
        osc.connect(self._envelope(gain, duration))
        osc.start()
        osc.stop(now + duration)

    def shot(self, weapon):
        noise, tone = {
            "pistol": ((0.17, 0.5, 3200), (260, 70, 0.11, 0.35)),
            "rifle": ((0.13, 0.5, 4200), (190, 60, 0.09, 0.3)),
            "m16a4": ((0.12, 0.52, 4800), (210, 65, 0.08, 0.3)),
            "p90": ((0.08, 0.4, 5600), (270, 95, 0.06, 0.24)),
            "ak47": ((0.19, 0.6, 2900), (150, 45, 0.13, 0.45)),
            "scarl": ((0.15, 0.52, 3600), (175, 52, 0.1, 0.36)),
            "shotgun": ((0.4, 0.9, 2600), (120, 35, 0.25, 0.6)),
        }[weapon]
        self._noise(*noise)
        self._tone(*tone, "sine")

    def hit(self, head):
        self._tone(1500 if head else 900, 1900 if head else 800, 0.06, 0.16, "triangle")

    def fall(self):
        self._noise(0.3, 0.45, 500)
        self._tone(95, 35, 0.22, 0.4, "sine")

    def groan(self, closeness, deep=False):
        """A wavering, throaty moan. `closeness` runs from 0 (far) to 1."""
        if not self.ctx:
            return
        now, length = self.ctx.currentTime, random.uniform(0.7, 1.4)
        pitch = random.uniform(48, 62) if deep else random.uniform(72, 125)
        throat = self.ctx.createBiquadFilter()
        throat.type = "bandpass"
        throat.Q.value = 3
        throat.frequency.setValueAtTime(random.uniform(260, 420), now)
        throat.frequency.linearRampToValueAtTime(random.uniform(500, 800), now + length * 0.4)
        throat.frequency.linearRampToValueAtTime(240, now + length)
        throat.connect(self._envelope(0.1 + 0.5 * closeness, length))
        for detune in (1, 1.02):
            osc = self.ctx.createOscillator()
            osc.type = "sawtooth"
            osc.frequency.setValueAtTime(pitch * detune, now)
            for i in range(1, 7):
                bend = 1 + 0.25 * (i < 4) + random.uniform(-0.1, 0.1)
                osc.frequency.linearRampToValueAtTime(pitch * detune * bend, now + length * i / 6)
            osc.connect(throat)
            osc.start()
            osc.stop(now + length)

    def empty(self):
        self._tone(900, 700, 0.04, 0.1)

    def reload_step(self, step):
        """A magazine or shell going in or out, or the bolt being worked."""
        length, loud, cutoff, tone = {
            "out": (0.07, 0.3, 2400, 300), "in": (0.08, 0.45, 3200, 210),
            "bolt": (0.12, 0.4, 5200, 420), "shell": (0.06, 0.38, 2800, 260),
        }[step]
        self._noise(length, loud, cutoff)
        self._tone(tone, tone * 0.7, 0.05, 0.1)

    def enemy_shot(self):
        self._noise(0.3, 0.25, 900)
        self._tone(240, 90, 0.28, 0.14, "sawtooth")

    def hurt(self):
        self._tone(170, 70, 0.2, 0.4, "sawtooth")

    def pickup(self):
        self._tone(520, 1040, 0.14, 0.2, "triangle")

    def wave(self):
        self._tone(220, 440, 0.5, 0.25, "triangle")

    def scratch(self):
        """A needle dragged across a record."""
        self._noise(0.22, 0.35, 5200)
        self._tone(1300, 260, 0.2, 0.12, "sawtooth")

    def lamp_broken(self):
        self._noise(0.35, 0.5, 9000)
        self._tone(2600, 700, 0.18, 0.12, "triangle")

    def power_cut(self):
        self._tone(130, 24, 1.8, 0.6, "sawtooth")
        self._noise(0.5, 0.6, 1200)

    def flicker(self):
        self._tone(1900, 1200, 0.03, 0.12)

    def screech(self):
        for pitch in (880, 933, 1310):
            self._tone(pitch, pitch * 0.45, 0.8, 0.13, "sawtooth")
        self._noise(0.6, 0.3, 5000)

    def boss(self):
        """Low, sour organ notes."""
        for pitch in (55, 65.4, 77.8, 110):
            self._tone(pitch, pitch * 0.97, 2.8, 0.22, "sawtooth")

    def victory(self):
        for pitch in (262, 330, 392, 523):
            self._tone(pitch, pitch * 1.002, 2.2, 0.16, "triangle")

    def windup(self):
        self._tone(70, 160, 0.8, 0.25, "sawtooth")

    def slam(self):
        self._tone(90, 22, 0.9, 0.9, "sine")
        self._noise(0.6, 0.8, 900)

    def swipe(self):
        self._noise(0.45, 0.35, 5000)

    def beam_charge(self, seconds):
        """A projector running up to speed."""
        self._tone(90, 900, seconds, 0.12, "sawtooth")
        self._ratchet(seconds, 14, 34)

    def beam(self, seconds):
        for pitch in (110, 111.5, 330):
            self._tone(pitch, pitch * 0.9, seconds, 0.16, "sawtooth")
        self._noise(0.95, 0.4, 7000)
        self._ratchet(seconds, 34, 30)

    def _ratchet(self, seconds, slow, fast):
        """Film clattering through a gate: a run of clicks."""
        if not self.ctx:
            return
        now = self.ctx.currentTime
        osc = self.ctx.createOscillator()
        osc.type = "sawtooth"
        osc.frequency.setValueAtTime(slow, now)
        osc.frequency.linearRampToValueAtTime(fast, now + seconds)
        click = self.ctx.createBiquadFilter()
        click.type = "highpass"
        click.frequency.value = 1800
        level = self.ctx.createGain()
        level.gain.setValueAtTime(0.5, now)
        level.gain.setValueAtTime(0.5, now + seconds * 0.85)
        level.gain.linearRampToValueAtTime(0, now + seconds)
        osc.connect(click)
        click.connect(level)
        level.connect(self.master)
        osc.start()
        osc.stop(now + seconds)

    def arm_lost(self):
        self._noise(0.4, 0.7, 3000)
        self._tone(420, 90, 0.7, 0.3, "sawtooth")
