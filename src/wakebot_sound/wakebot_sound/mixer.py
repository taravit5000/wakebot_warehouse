"""Puts the wheel sound, the knocks and the floor sounds together. No ROS in here."""

import json

import numpy as np

from .contacts import Contacts, Thing
from .objects import ObjectSound, _band
from .synth import WheelSound

WHEEL_AT = (
    (0.10, 0.13),
    (0.10, -0.13),
    (-0.10, 0.13),
    (-0.10, -0.13),
)  # front left, front right, rear left, rear right


class Scene:
    """What stands where, read from the scene.json of a map. Tells which things knock, slide or roll, and what the wheels stand on."""

    def __init__(self, path, robot="wakebot"):
        d = json.load(open(path))
        r = d["robot"]
        self.robot = robot
        T = [Thing(robot, ("box", r["length"], r["width"]), "aluminium", size=0.39)]
        T += [
            Thing(f["name"], ("box", *f["size"][:2]), f["material"], f["x"], f["y"], f["yaw"], fixed=True)
            for f in d["fixed"]
        ]
        T += [
            Thing(
                m["name"],
                tuple(m["shape"][:2]) if m["shape"][0] == "round" else tuple(m["shape"][:3]),
                m["material"],
                m["x"],
                m["y"],
                m["yaw"],
                rolls=m["rolls"],
            )
            for m in d["moving"]
        ]
        T += [Thing(c["name"], ("box", 0.92, 0.56), "steel", *c["points"][0]) for c in d.get("carts", [])]
        self.contacts, self.ground, self.moving = Contacts(T), d["ground"], [m["name"] for m in d["moving"]]
        self.names = {t.name for t in T if not t.fixed}

    def update(self, t, poses):
        """Returns (knocks [(material, strength, size)], steady sounds {kind: (speed, pan)})."""
        knocks = []
        things = self.contacts.things
        for a, b, v in self.contacts.update(t, poses):
            for q, other in ((a, b), (b, a)):
                k = v / 0.7 * (0.55 if q.name == self.robot else 1.0) * (1.25 if other.fixed else 1.0)
                knocks.append((q.material, min(1.3, k), q.size))
        steady = {}
        for n in self.moving:
            q = things[n]
            if q.speed > 0.015:
                kind = ("roll:" if q.rolls else "slide:") + q.material
                steady[kind] = (max(q.speed, steady.get(kind, (0, 0))[0]), 0.0)
        r = things[self.robot]
        c, s = np.cos(r.yaw), np.sin(r.yaw)
        for g in self.ground:
            on = sum(
                abs(r.x + u * c - v * s - g["x"]) < g["size"][0] / 2
                and abs(r.y + u * s + v * c - g["y"]) < g["size"][1] / 2
                for u, v in WHEEL_AT
            )
            if on and r.speed > 0.01:
                steady["on:" + g["kind"]] = (r.speed * on / 4, 0.0)
        return knocks, steady


class Hall:
    """The echo of a hall with a concrete floor: a few early reflections and a short, soft tail."""

    EARLY = (
        (0.0031, 0.27),
        (0.0113, -0.16),
        (0.0187, 0.13),
        (0.0291, -0.10),
        (0.0412, 0.08),
    )  # seconds, strength
    TAIL = (0.0323, 0.0364, 0.0407, 0.0449, 0.0498, 0.0544)  # seconds between two echoes
    LASTS = 0.40  # s, until the tail is gone

    def __init__(self, rate, wet=0.10):
        self.wet = wet
        self.early = [(int(t * rate), a) for t, a in self.EARLY]
        self.loops = [(int(t * rate), 10 ** (-3 * t / self.LASTS)) for t in self.TAIL]
        self.size = max(d for d, _ in self.loops) + 2
        self.dry = np.zeros((self.size, 2))
        self.back = [np.zeros((self.size, 2)) for _ in self.loops]

    def block(self, x):
        n = len(x)
        if n > self.loops[0][0]:
            return np.concatenate([self.block(p) for p in np.array_split(x, 1 + n // self.loops[0][0])])
        dry = np.concatenate([self.dry, x])
        out = x + sum(a * dry[self.size - d : self.size - d + n] for d, a in self.early)
        for k, (d, g) in enumerate(
            self.loops
        ):  # every echo is a little weaker and duller than the one before
            y = self.back[k]
            i = self.size - d
            new = x[:, ::-1] * 0.4 + g * (0.6 * y[i : i + n] + 0.4 * y[i - 1 : i - 1 + n])
            self.back[k] = np.concatenate([y, new])[n:]
            out += self.wet * (-1) ** k * new
        self.dry = dry[n:]
        return out


def tone(rate, notes):
    """A short, soft signal. notes: (start in s, Hz, length in s)"""
    n = int(rate * max(a + 3 * b for a, _, b in notes))
    t, x = np.arange(n) / rate, np.zeros(n)
    for start, hz, length in notes:
        u = np.maximum(0, t - start)
        wave = (
            np.sin(2 * np.pi * hz * u) + 0.18 * np.sin(4 * np.pi * hz * u) + 0.05 * np.sin(6 * np.pi * hz * u)
        )
        x += wave * np.minimum(1, u / 0.012) * np.exp(-u / (0.45 * length))
    return x * np.minimum(1, (t[-1] - t) / 0.05) / np.abs(x).max()


class Mixer:
    def __init__(self, rate=48000, volume=0.6, ambient=0.25, **wheel):
        """ambient: how loud the hall is when nothing moves (ventilation, machines far away). 0: silence."""
        self.rate, self.volume, self.ambient = rate, volume, ambient
        self.wheels = WheelSound(rate, volume=1.0, **wheel)
        self.objects, self.hall = ObjectSound(rate), Hall(rate)
        self.speeds, self.pitch, self.steady = [0.0] * 4, 0.0, {}
        r = np.random.default_rng(1)
        noise = lambda seconds, lo, hi: np.stack(
            [_band(r, int(seconds * rate), rate, lo, hi) for _ in range(2)], 1
        )
        # two loops of different length: together they repeat only after some minutes
        self.air = noise(7.3, 45, 240) + 0.16 * noise(7.3, 300, 2200)
        self.far = noise(11.1, 95, 330)
        self.time = 0
        self.signals = {
            "charging": 0.050 * tone(rate, ((0.0, 392.0, 0.22), (0.16, 587.3, 0.42))),
            "done": 0.055 * tone(rate, ((0.0, 523.3, 0.22), (0.14, 659.3, 0.22), (0.28, 784.0, 0.50))),
        }
        self.playing = []
        self.loud = volume

    def knock(self, material, strength, size=0.3):
        self.objects.hit(material, strength, size)

    def play(self, name):
        """A short signal: "charging" or "done"."""
        self.playing.append([self.signals[name], 0])

    def block(self, n):
        t = self.time + np.arange(n)
        self.time += n
        x = self.wheels.block(self.speeds, n, self.pitch) + 1.7 * self.objects.block(self.steady, n)
        for q in self.playing:
            part = q[0][q[1] : q[1] + n]
            x[: len(part)] += part[:, None]
            q[1] += n
        self.playing = [q for q in self.playing if q[1] < len(q[0])]
        x = self.hall.block(x)
        if self.ambient:  # machines far away come and go
            s = t[0] / self.rate
            swell = 0.35 + 0.65 * np.sin(np.pi * s / 37) ** 2 * np.sin(np.pi * s / 61 + 1) ** 2
            x += self.ambient * (
                0.018 * self.air[t % len(self.air)] + 0.014 * swell * self.far[t % len(self.far)]
            )
        loud, self.loud = self.loud, self.loud + (self.volume - self.loud) * min(1.0, n / (0.08 * self.rate))
        return np.tanh(x * (loud + (self.loud - loud) * (np.arange(1, n + 1) / n))[:, None])


def pcm(x):
    return (np.clip(x, -1, 1) * 32000).astype("<i2").tobytes()
