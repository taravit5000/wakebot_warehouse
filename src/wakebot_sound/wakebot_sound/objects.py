"""Sounds of things: knocks, scraping, rolling, and wheels on water, steel or wood. Only needs numpy.

Each material rings at its own frequencies. Steel rings long and bright, cardboard gives a short dull thud.
To add a material, copy one line in MATERIALS and change the numbers.
"""

import numpy as np

# modes: (Hz, seconds to fade, strength) for an object about 0.3 m big.  noise: (strength, low Hz, high Hz, seconds)
# scrape: how loud it is when it slides over the floor
MATERIALS = {
    "steel": dict(
        modes=[
            (212, 0.50, 0.35),
            (391, 0.46, 0.6),
            (648, 0.40, 0.9),
            (1043, 0.32, 1.0),
            (1717, 0.24, 0.9),
            (2660, 0.16, 0.65),
            (4120, 0.09, 0.4),
        ],
        noise=(0.25, 1500, 9000, 0.004),
        scrape=0.9,
    ),
    "aluminium": dict(
        modes=[(840, 0.05, 0.5), (1490, 0.04, 0.5), (2380, 0.03, 0.35)],
        noise=(0.3, 1200, 8000, 0.004),
        scrape=0.5,
    ),
    "cardboard": dict(
        modes=[(82, 0.030, 1.0), (151, 0.022, 0.7), (270, 0.014, 0.3)],
        noise=(0.35, 100, 700, 0.014),
        scrape=0.55,
    ),
    "plastic": dict(
        modes=[(330, 0.035, 0.8), (615, 0.028, 1.0), (1120, 0.018, 0.7), (1950, 0.010, 0.4)],
        noise=(0.35, 700, 5000, 0.006),
        scrape=0.7,
    ),
    "rubber": dict(
        modes=[(128, 0.11, 1.0), (231, 0.08, 0.9), (446, 0.040, 0.5)],
        noise=(0.18, 200, 1800, 0.008),
        scrape=0.4,
    ),
    "wood": dict(
        modes=[(150, 0.06, 1.0), (290, 0.045, 0.8), (540, 0.03, 0.5), (980, 0.015, 0.25)],
        noise=(0.3, 300, 2500, 0.008),
        scrape=0.6,
    ),
    "concrete": dict(modes=[(120, 0.02, 0.6), (260, 0.012, 0.4)], noise=(0.6, 300, 3000, 0.008), scrape=0.5),
}


def _band(rng, n, rate, lo, hi):
    f = np.fft.rfftfreq(n, 1 / rate)
    s = (
        np.exp(2j * np.pi * rng.random(f.size))
        / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
        / np.sqrt(1 + (f / hi) ** 6)
    )
    s[0] = 0
    x = np.fft.irfft(s, n)
    return x / x.std()


class ObjectSound:
    def __init__(self, rate=48000, seed=5):
        self.rate, self.rng = rate, np.random.default_rng(seed)
        self.voices, self.loops, self.level, self.at = [], {}, {}, {}

    def hit(self, material, strength, size=0.3, pan=0.0):
        """One knock. strength 0 to 1 (1 is a hard bump at 0.7 m/s), size in metres, pan -1 right to 1 left."""
        m = MATERIALS[material]
        strength = float(np.clip(strength, 0, 1.5))
        if strength < 0.01:
            return
        length = min(2.5, max(d for _, d, _ in m["modes"]) * 7)
        t = np.arange(int(length * self.rate)) / self.rate
        k = np.clip((0.3 / size) ** 0.7, 0.5, 2.2)
        x = np.zeros(t.size)
        for i, (f, d, a) in enumerate(m["modes"]):
            bright = strength ** (0.12 * i)  # a soft touch wakes up fewer high tones
            x += (
                a
                * bright
                * self.rng.uniform(0.8, 1.2)
                * np.exp(-t / (d * k**-0.4))
                * np.sin(2 * np.pi * f * k * t)
            )
        a, lo, hi, d = m["noise"]
        b = int(min(t.size, d * 8 * self.rate))
        x[:b] += a * _band(self.rng, b, self.rate, lo, hi) * np.exp(-t[:b] / d)
        x *= np.minimum(1, (t[-1] - t) / 0.02) * np.minimum(1, t / 0.0006)
        self.voices.append([0.80 * strength**0.75 * x / np.abs(x).max(), 0, pan])
        self.voices = self.voices[-24:]

    def _loop(self, kind):
        """4 s of steady sound for one thing: 'slide:steel', 'roll:rubber', 'on:water' and so on."""
        if kind in self.loops:
            return self.loops[kind]
        n = 4 * self.rate
        what, m = kind.split(":")
        r = self.rng
        if m == "water":
            x = 0.5 * _band(r, n, self.rate, 1800, 7500)
            for _ in range(260):  # little drops: short tones that rise
                j = r.integers(0, n)
                L = int(r.uniform(0.006, 0.022) * self.rate)
                t = np.arange(L) / self.rate
                f = r.uniform(700, 2600)
                x[(j + np.arange(L)) % n] += (
                    r.uniform(0.6, 2.2) * np.sin(2 * np.pi * (f + 22000 * t) * t) * np.hanning(L)
                )
        else:
            t = np.arange(int(0.5 * self.rate)) / self.rate
            ir = sum(
                a * np.exp(-t / min(d, 0.12)) * np.sin(2 * np.pi * f * t) for f, d, a in MATERIALS[m]["modes"]
            )
            rough = _band(r, n, self.rate, 60, 3500) * (1 + 0.7 * _band(r, n, self.rate, 2, 14))
            x = np.fft.irfft(
                np.fft.rfft(rough) * np.fft.rfft(ir, n), n
            )  # the rough floor shakes the object, and it rings
            x = x / x.std() + (0.5 * rough / rough.std() if what != "roll" else 0)
            if what == "roll":
                x = np.fft.irfft(np.fft.rfft(x) / (1 + (np.fft.rfftfreq(n, 1 / self.rate) / 420) ** 2), n)
        self.loops[kind] = x / x.std()
        return self.loops[kind]

    def block(self, steady, n):
        """n samples of stereo sound. steady: {kind: (speed in m/s, pan)} for everything that slides or rolls now."""
        out = np.zeros((n, 2))
        for kind in set(steady) | set(self.level):
            v, pan = steady.get(kind, (0.0, self.level.get(kind, (0, 0))[1]))
            v0 = self.level.get(kind, (0.0, 0.0))[0]
            v = v + (v0 - v) * np.exp(-n / self.rate / 0.04)
            if v < 0.004 and v0 < 0.004:
                self.level.pop(kind, None)
                continue
            x = self._loop(kind)
            s = np.linspace(v0, v, n, endpoint=False)
            pos = self.at.get(kind, 0.0) + np.cumsum(0.65 + 0.9 * s)
            self.at[kind] = pos[-1] % x.size
            i = pos.astype(int)
            f = pos - i  # faster also sounds higher
            y = x[i % x.size] * (1 - f) + x[(i + 1) % x.size] * f
            a = {
                "slide": 0.13 * MATERIALS.get(kind.split(":")[1], dict(scrape=0.6))["scrape"],
                "roll": 0.15,
                "on": 0.11,
            }[kind.split(":")[0]]
            out += (a * np.minimum(1.4, s / 0.5) ** 0.8 * y)[:, None] * [[0.5 + 0.3 * pan, 0.5 - 0.3 * pan]]
            self.level[kind] = (v, pan)
        for q in self.voices:
            y = q[0][q[1] : q[1] + n]
            out[: y.size] += y[:, None] * [[0.5 + 0.3 * q[2], 0.5 - 0.3 * q[2]]]
            q[1] += n
        self.voices = [q for q in self.voices if q[1] < q[0].size]
        return out
