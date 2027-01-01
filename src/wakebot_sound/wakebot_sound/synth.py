"""Makes the sound of four Mecanum wheels from their speeds. Only needs numpy.

A small wheeled robot does not hum a clean note. Recordings show a rough, unsteady whirr, strongest between 600 and 5000 Hz.
What you hear, for each wheel:
  gears     three pairs of gears. Pitch = teeth x gear ratio x wheel turns per second, with overtones that waver.
  rollers   the whirr swells 9 times for each wheel turn, once for each roller. No two rollers are the same.
  clatter   the free rollers touch their holders: small dry clicks. They melt together when the wheel turns fast.
  floor     grit on concrete, louder with speed, and louder when the rollers turn on their own axles (sideways, turning).
Everything is silent when the wheels stand still.
"""

import numpy as np

WHEELS = ("front_left", "front_right", "rear_left", "rear_right")
SIDE = np.array([1.0, -1.0, 1.0, -1.0])  # +1 left, -1 right
DIAGONAL = np.array([1.0, -1.0, -1.0, 1.0])  # the way the rollers point
TEETH = np.array(
    [1.0, 1 / 2.62, 1 / 2.62 / 2.9]
)  # tooth rate of the three gear pairs, compared with the first
PAIR = np.array([1.0, 0.55, 0.35])  # how loud each pair is
OVERTONES = np.array([1.0, 0.85, 0.6, 0.42, 0.25])
# loudness of the grit on concrete: (Hz, dB). Soft above 5 kHz, so it stays pleasant for hours
GRIT = (
    (60, -12),
    (150, -4),
    (300, -5),
    (520, -13),
    (750, -7),
    (1200, -4),
    (2500, -4),
    (4500, -8),
    (6500, -19),
    (10000, -34),
)
TAU = 2 * np.pi


class WheelSound:
    def __init__(
        self,
        rate=48000,
        gear_ratio=46.85,
        pinion_teeth=12,
        rollers=9,
        wheel_radius=0.04,
        roller_radius=0.0085,
        half_track=0.13,
        track_plus_base=0.23,
        full_speed=17.5,
        volume=0.7,
        seed=11,
    ):
        """full_speed: wheel speed in rad/s that counts as loud (17.5 rad/s is 0.7 m/s)."""
        self.rate, self.gear, self.teeth, self.rollers = rate, gear_ratio, pinion_teeth, rollers
        self.r, self.rr, self.ly, self.k = wheel_radius, roller_radius, half_track, track_plus_base
        self.full, self.volume = full_speed, volume
        rng = self.rng = np.random.default_rng(seed)
        self.speed = np.zeros(4)  # smoothed wheel speeds, rad/s
        self.turn = rng.random(4)  # wheel angle in turns
        self.motor = rng.random(4)  # motor angle in turns
        self.load = 0.0
        self.even = rng.normal(0, 0.010, 4)  # no motor runs exactly like the next one
        self.own = np.exp(rng.normal(0, 0.35, (4, rollers)))  # every roller has its own strength
        self.amount = PAIR[:, None] * OVERTONES * rng.uniform(0.6, 1.2, (4, 3, 5))
        self.start = np.exp(1j * TAU * rng.random((4, 3, 5)))
        self.shaft = TAU * rng.random((4, 2))
        self.grit = self._grit(7)
        # slow random movements, as long loops. Every use reads them at another place
        self.waver = {hz: self._waver(hz, 11) for hz in (4, 24, 38)}
        size = self.waver[4].size
        self.at = rng.integers(0, size, (4, 1 + 3 + 3))
        self.grit_at = rng.integers(0, self.grit.size, 4)
        self.click = self._click()
        self.tail = np.zeros((4, self.click.shape[1] + int(0.012 * rate)))
        self.pan = np.stack([0.5 + 0.16 * SIDE, 0.5 - 0.16 * SIDE], 1)

    # ---- raw material, made once ----
    def _grit(self, seconds):
        n = self.rate * seconds
        f = np.fft.rfftfreq(n, 1 / self.rate)
        hz, db = np.array(GRIT, float).T
        s = 10 ** (np.interp(f, np.r_[0, hz, self.rate / 2], np.r_[-60, db, -70]) / 20)
        x = np.fft.irfft(s * np.exp(1j * TAU * self.rng.random(f.size)), n)
        return x / x.std()

    def _waver(self, hz, seconds):
        """A random line that moves about hz times per second and repeats without a jump."""
        n, m = self.rate * seconds, 2 * hz * seconds
        knots = self.rng.normal(0, 1, m)
        return np.interp(np.arange(n) * m / n, np.arange(m + 1), np.r_[knots, knots[0]])

    def _click(self):
        """A roller that touches its holder: many short, close resonances. A dry click, not a note."""
        t, out = np.arange(int(0.022 * self.rate)) / self.rate, []
        for _ in range(4):
            f = np.exp(self.rng.uniform(np.log(750), np.log(5200), 60))
            decay = 0.0050 * (f / 750) ** -0.75 * self.rng.uniform(0.6, 1.5, 60)
            a = self.rng.normal(0, 1, 60) * (f / 750) ** -0.45
            x = (a[:, None] * np.exp(-t / decay[:, None]) * np.sin(TAU * f[:, None] * t)).sum(0)
            x *= np.minimum(1, t / 0.0002) * np.minimum(1, (t[-1] - t) / 0.004)
            out.append(x / np.abs(x).max())
        return np.array(out)

    # ---- how the wheels move ----
    def gear_pitch(self, wheel_speed):
        """Main gear pitch in Hz for a wheel speed in rad/s."""
        return self.teeth * self.gear * abs(wheel_speed) / TAU

    def roller_spin(self, w):
        """How fast the rollers turn on their own axles, rad/s."""
        w = np.asarray(w, float)
        side = SIDE.reshape(4, *[1] * (w.ndim - 1))
        vx = self.r * w.mean(0)
        wz = -self.r * (side * w).mean(0) / self.k
        return np.sqrt(2) * (self.r * w - (vx - side * wz * self.ly)) / self.rr

    def _slow(self, hz, which, n):
        loop = self.waver[hz]
        return loop[(self.at[:, which, None] + np.arange(n)) % loop.size]

    def block(self, wheel_speeds, n, pitch=0.0):
        """n samples of stereo sound, shape (n, 2), values between -1 and 1.

        wheel_speeds: front left, front right, rear left, rear right in rad/s. pitch: slope of the robot in rad.
        """
        want = np.nan_to_num(np.asarray(wheel_speeds, float))
        dt, s = n / self.rate, np.arange(1, n + 1) / n
        new = want + (self.speed - want) * np.exp(-dt / 0.045)
        new[(np.abs(new) < 0.02) & (np.abs(want) < 0.02)] = 0.0
        # motors work harder when they speed up and on a slope: louder
        load = min(1.0, np.abs(new - self.speed).mean() / dt / 90 + 2.5 * abs(np.sin(pitch)))
        before, self.load = self.load, load + (self.load - load) * np.exp(-dt / 0.12)
        if not new.any() and not self.speed.any() and not self.tail.any():
            return np.zeros((n, 2))
        hard = 1 + 0.45 * (before + (self.load - before) * s)
        w = self.speed[:, None] + (new - self.speed)[:, None] * s
        a = np.abs(w)
        level = np.minimum(1.5, a / self.full) ** 0.85 * np.minimum(1, a / 1.2)
        across = self.r * np.abs((DIAGONAL[:, None] * w).mean(0))
        across += self.r * np.abs((SIDE[:, None] * w).mean(0)) / self.k * self.ly
        across = np.minimum(1.3, across / 0.5)
        turn = self.turn[:, None] + np.cumsum(w, 1) / self.rate / TAU
        uneven = w * (1 + self.even[:, None] + 0.006 * self._slow(4, 0, n))
        motor = self.motor[:, None] + np.cumsum(uneven, 1) / self.rate / TAU * self.gear
        # one swell for every roller that carries the wheel
        p = turn * self.rollers
        c = np.floor(p)
        part, which = p - c, c.astype(int) % self.rollers
        swell = np.exp(-(((part - 0.12) / 0.13) ** 2)) + 0.45 * np.exp(-(((part - 0.55) / 0.20) ** 2))
        swell *= np.take_along_axis(self.own, which, 1)
        flutter = 0.42 + 0.60 * (1 + across) * swell
        # gears
        shaft = (
            1
            + 0.55 * np.sin(TAU * motor + self.shaft[:, :1])
            + 0.25 * np.sin(2 * TAU * motor + self.shaft[:, 1:])
        )
        tone = np.zeros((4, n))
        f0, f1 = (
            self.teeth * self.gear * np.abs(v)[:, None, None] / TAU * TEETH[:, None] * np.arange(1, 6)
            for v in (self.speed, new)
        )
        size = lambda f: self.amount * np.clip(f / 500, 0.15, 1) / (1 + (f / 4300) ** 6)
        b0, b1 = size(f0), size(f1)
        for k in range(3):
            phase = TAU * self.teeth * TEETH[k] * motor + 0.55 * self._slow(24, 1 + k, n)
            z, one = np.exp(1j * phase), 1.0
            x = np.zeros((4, n))
            for h in range(5):
                one = one * z
                x += (one * self.start[:, k, h, None]).imag * (
                    b0[:, k, h, None] * (1 - s) + b1[:, k, h, None] * s
                )
            tone += x * np.clip(0.55 + 0.45 * self._slow(38, 4 + k, n), 0, 2.2)
        # grit on the floor
        i = (self.grit_at[:, None] + np.arange(n)) % self.grit.size
        hiss = self.grit[i] * flutter * (1 + 0.35 * (shaft - 1)) * (1 + 0.45 * across)
        out = level * hard * (0.46 * tone * shaft * (0.65 + 0.45 * flutter) + 0.40 * hiss)
        out += self._clatter(c, which, level, across, n)
        self.speed, self.at = new, (self.at + n) % self.waver[4].size
        self.grit_at = (self.grit_at + n) % self.grit.size
        self.turn, self.motor = turn[:, -1] % (100 * self.rollers), motor[:, -1] % 1000 + 0.0
        return np.tanh(0.115 * self.volume * (out.T @ self.pan))

    def _clatter(self, count, which, level, across, n):
        """Every roller that lands gives a click and a few smaller ones, when it bounces in its holder."""
        first = np.floor(self.turn * self.rollers)[:, None]
        lands = np.diff(count, axis=1, prepend=first) != 0
        out, L, late = np.zeros((4, n)), self.click.shape[1], int(0.011 * self.rate)
        for q in range(4):
            y = np.concatenate([self.tail[q], np.zeros(n)])
            for j in np.flatnonzero(lands[q]):
                a = (
                    2.6
                    * self.own[q, which[q, j]]
                    * level[q, j]
                    * (1 + 0.75 * across[j])
                    * self.rng.uniform(0.7, 1.2)
                )
                for _ in range(1 + self.rng.integers(1, 4)):
                    y[j : j + L] += a * self.click[q]
                    j += int(self.rng.uniform(0.07, 0.3) * late)
                    a *= self.rng.uniform(-0.8, 0.8)
            out[q], self.tail[q] = y[:n], y[n : n + self.tail.shape[1]]
        self.tail[np.abs(self.tail) < 1e-9] = 0
        return out
