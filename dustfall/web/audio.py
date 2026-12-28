"""Every sound is synthesised, so the game ships no audio files."""

import random
from array import array

from .interop import window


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

    def _envelope(self, gain, duration):
        node = self.ctx.createGain()
        now = self.ctx.currentTime
        node.gain.setValueAtTime(gain, now)
        node.gain.exponentialRampToValueAtTime(0.001, now + duration)
        node.connect(self.master)
        return node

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

    def reload(self):
        self._tone(420, 300, 0.06, 0.12)

    def reloaded(self):
        self._tone(300, 620, 0.08, 0.14)

    def enemy_shot(self):
        self._noise(0.3, 0.25, 900)
        self._tone(240, 90, 0.28, 0.14, "sawtooth")

    def hurt(self):
        self._tone(170, 70, 0.2, 0.4, "sawtooth")

    def pickup(self):
        self._tone(520, 1040, 0.14, 0.2, "triangle")

    def wave(self):
        self._tone(220, 440, 0.5, 0.25, "triangle")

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
