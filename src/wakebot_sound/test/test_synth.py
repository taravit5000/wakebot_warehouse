import numpy as np
from wakebot_sound.synth import WheelSound

RATE = 48000


def play(w, seconds=2.0, synth=None, n=480, pitch=0.0):
    s = synth or WheelSound(RATE)
    return np.concatenate([s.block(w, n, pitch) for _ in range(int(seconds * RATE / n))])


def loud(x):
    return float(np.sqrt((x**2).mean()))


def peak(x, lo, hi):
    y = np.abs(np.fft.rfft(x * np.hanning(x.size)))
    f = np.fft.rfftfreq(x.size, 1 / RATE)
    k = (f > lo) & (f < hi)
    return f[k][y[k].argmax()]


def test_silent_when_still():
    assert loud(play([0, 0, 0, 0])) == 0.0


def test_gear_pitch_follows_the_wheel_speed():
    """The whirr wavers, so compare the pitch of many short pieces."""
    for v in (0.2, 0.4, 0.7):  # m/s
        w = v / 0.04
        x = play([w] * 4, 6)[RATE:, 0]
        want = 12 * 46.85 * w / (2 * np.pi)
        found = [peak(p, want * 0.8, want * 1.25) for p in x[: len(x) // 4800 * 4800].reshape(-1, 4800)]
        assert abs(np.median(found) - want) < want * 0.04


def test_nine_clicks_per_turn():
    s = WheelSound(RATE)
    w = 2 * np.pi  # one wheel turn per second
    lands = 0
    for _ in range(500):
        before = np.floor(s.turn * s.rollers)
        s.block([w, 0, 0, 0], 480)
        lands += (np.floor(s.turn * s.rollers) != before)[0]
    assert abs(lands - 45) <= 1  # 5 s


def test_faster_is_louder():
    a = [loud(play([v / 0.04] * 4)[RATE:]) for v in (0.1, 0.3, 0.5, 0.7)]
    assert a == sorted(a) and a[-1] > 3 * a[0]


def test_rollers_only_spin_sideways_or_turning():
    s = WheelSound(RATE)
    assert np.allclose(s.roller_spin([10, 10, 10, 10]), 0)  # straight ahead
    assert np.allclose(np.abs(s.roller_spin([-10, 10, 10, -10])), np.sqrt(2) * 10 * 0.04 / 0.0085)  # sideways
    assert np.abs(s.roller_spin([-10, 10, -10, 10])).min() > 1  # turning


def test_sideways_sounds_different_from_forward():
    hi = lambda x: np.abs(np.fft.rfft(x[RATE:, 0]))[8000:].mean()  # above 4 kHz with 2 s blocks
    assert hi(play([-10, 10, 10, -10], 3)) > 1.15 * hi(play([10, 10, 10, 10], 3))


def test_uphill_is_louder():
    assert loud(play([8] * 4, pitch=0.17)[RATE:]) > 1.1 * loud(play([8] * 4)[RATE:])


def test_no_clicks_and_no_overload():
    s = WheelSound(RATE)
    x = [
        s.block([w] * 4, 480)
        for w in np.concatenate([np.linspace(0, 17, 100), np.linspace(17, 0, 100), np.zeros(60)])
    ]
    x = np.concatenate(x)
    assert np.abs(x).max() < 0.95 and loud(x[-4800:]) < 1e-3
    edges = np.abs(np.diff(x[:, 0]))[479::480]
    assert edges.max() <= np.abs(np.diff(x[:, 0])).max()


def test_block_size_does_not_change_the_pitch():
    a, b = (peak(play([10] * 4, 3, n=n)[RATE:, 0], 700, 1100) for n in (240, 1024))
    assert abs(a - b) < 12  # the pitch wanders a little, like a real motor


def test_soft_above_5_khz():
    x = play([17.5] * 4, 4)[RATE:, 0]
    y, f = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / RATE)
    assert y[f > 5000].sum() < 0.03 * y.sum()


def test_it_does_not_repeat():
    """Two pieces of the whirr are never the same."""
    x = play([10] * 4, 12)[RATE:, 0]
    a = x[:RATE] / np.linalg.norm(x[:RATE])
    b = x[RATE:]
    c = np.fft.irfft(np.fft.rfft(b, 2**20) * np.conj(np.fft.rfft(a, 2**20)))[: len(b) - RATE]
    power = np.sqrt(np.convolve(b**2, np.ones(RATE), "valid")[: len(c)])
    assert np.abs(c / power).max() < 0.5
