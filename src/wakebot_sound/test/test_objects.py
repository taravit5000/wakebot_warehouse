import math

import numpy as np
from wakebot_sound.contacts import Contacts, Thing, gap
from wakebot_sound.objects import MATERIALS, ObjectSound

RATE = 48000


def ring(material, strength=0.7):
    s = ObjectSound(RATE)
    s.hit(material, strength)
    return np.concatenate([s.block({}, 480) for _ in range(150)])[:, 0]


def length(x):
    e = np.cumsum(x[::-1] ** 2)[::-1]
    return np.argmax(e < e[0] * 0.001) / RATE


def centre(x):
    y = np.abs(np.fft.rfft(x)) ** 2
    return (y * np.fft.rfftfreq(x.size, 1 / RATE)).sum() / y.sum()


def test_steel_rings_long_and_bright_cardboard_is_short_and_dull():
    s, c = ring("steel"), ring("cardboard")
    assert length(s) > 8 * length(c) and centre(s) > 3 * centre(c)


def test_every_material_sounds_different():
    q = [
        (np.log(centre(x)), np.log(length(x))) for x in (ring(m) for m in MATERIALS)
    ]  # brightness and length
    assert min(math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(q) for b in q[i + 1 :]) > 0.15


def test_harder_is_louder():
    a = [np.abs(ring("steel", v)).max() for v in (0.1, 0.4, 1.0)]
    assert a == sorted(a) and a[2] > 3 * a[0]


def test_scraping_follows_the_speed_and_stops():
    s = ObjectSound(RATE)
    L = lambda v, k=60: np.sqrt(
        (np.concatenate([s.block({"slide:steel": (v, 0)}, 480) for _ in range(k)])[-9600:] ** 2).mean()
    )
    a, b, c = L(0.1), L(0.5), L(0.0)
    assert b > 2 * a > 0 and c < 1e-4


def test_water_and_rolling_make_sound():
    s = ObjectSound(RATE)
    for k in ("on:water", "on:steel", "on:wood", "roll:rubber"):
        x = np.concatenate([s.block({k: (0.4, 0)}, 480) for _ in range(50)])
        assert 0.01 < np.sqrt((x[-4800:] ** 2).mean()) < 0.3 and np.abs(x).max() < 1


def test_gap():
    r = Thing("robot", ("box", 0.4, 0.4), "aluminium")
    b = Thing("ball", ("round", 0.1), "rubber", 0.5, 0)
    w = Thing("w", ("box", 0.4, 0.4), "steel", 0.5, 0.5, math.pi / 4)
    assert abs(gap(r, b) - 0.2) < 1e-9 and abs(gap(b, r) - 0.2) < 1e-9
    b.at(0.25, 0, 0)
    assert gap(r, b) < 0
    w.at(0.6, 0, 0)
    assert abs(gap(r, w) - 0.2) < 1e-9
    w.at(0.39, 0, 0)
    assert gap(r, w) < 0


def drive(things, move, seconds=3.0, dt=1 / 60):
    c = Contacts(things)
    out = []
    for i in range(int(seconds / dt)):
        out += [(round(i * dt, 2), a.name, b.name, v) for a, b, v in c.update(i * dt, move(i * dt))]
    return out, c


def test_one_knock_when_the_robot_starts_pushing_a_box():
    T = [Thing("robot", ("box", 0.4, 0.4), "aluminium"), Thing("box", ("box", 0.3, 0.3), "cardboard", 1.0, 0)]
    out, _ = drive(T, lambda t: {"robot": (0.4 * t, 0, 0), "box": (max(1.0, 0.4 * t + 0.35), 0, 0)})
    assert len(out) == 1 and abs(out[0][3] - 0.4) < 0.05 and abs(out[0][0] - 1.63) < 0.06


def test_bumping_a_fixed_rack_and_staying_there_is_one_knock():
    T = [
        Thing("robot", ("box", 0.4, 0.4), "aluminium"),
        Thing("rack", ("box", 1, 4), "steel", 1.5, 0, fixed=True),
    ]
    out, c = drive(T, lambda t: {"robot": (min(0.8, 0.5 * t), 0, 0)})
    assert len(out) == 1 and c.touching("robot") == ["rack"]


def test_no_knock_when_driving_past_or_starting_next_to_it():
    T = lambda: [
        Thing("robot", ("box", 0.4, 0.4), "aluminium"),
        Thing("rack", ("box", 1, 4), "steel", 0.71, 0, fixed=True),
    ]
    assert (
        not drive(T(), lambda t: {"robot": (0, 0.5 * t, 0)})[0]
        and not drive(T(), lambda t: {"robot": (-0.5 * max(0, t - 1), 0, 0)})[0]
    )
