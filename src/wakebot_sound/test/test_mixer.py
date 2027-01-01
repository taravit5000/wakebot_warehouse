import json

import numpy as np
from wakebot_sound.contacts import Together
from wakebot_sound.mixer import Mixer, Scene


def scene(tmp_path):
    d = dict(
        robot=dict(length=0.388, width=0.376),
        fixed=[dict(name="rack", x=3.0, y=0.0, yaw=0.0, size=[0.5, 4, 1.3], material="steel")],
        moving=[
            dict(
                name="ball", x=1.0, y=0.0, yaw=0.0, shape=["round", 0.11, 0.22], material="rubber", rolls=True
            )
        ],
        ground=[dict(kind="water", x=0.0, y=2.0, size=[1.0, 1.0])],
    )
    p = tmp_path / "s.json"
    p.write_text(json.dumps(d))
    return Scene(str(p), "r")


def test_ball_knock_roll_and_water(tmp_path):
    s = scene(tmp_path)
    K = []
    S = set()
    for i in range(240):
        t = i / 60
        k, st = s.update(t, {"r": (0.4 * t, 0, 0), "ball": (max(1.0, 0.5 * t + 0.10), 0, 0)})
        K += [q[0] for q in k]
        S |= set(st)
    assert K.count("rubber") == 1 and K.count("aluminium") == 1 and S == {"roll:rubber"}
    b = {"ball": (2.0, 0, 0)}
    s.update(4.02, b | {"r": (0, 2, 0)})
    assert s.update(4.04, b | {"r": (0.01, 2, 0)})[1].keys() == {"on:water"}


def test_mixer_is_quiet_when_nothing_happens_and_never_overloads():
    m = Mixer(ambient=0.0)
    assert np.abs(np.concatenate([m.block(480) for _ in range(50)])).max() == 0
    m.speeds = [17.5] * 4
    m.steady = {"slide:steel": (0.7, 0), "on:water": (0.7, 0), "roll:rubber": (0.7, 0)}
    [m.knock("steel", 1.3) for _ in range(4)]
    x = np.concatenate([m.block(480) for _ in range(100)])
    assert 0.05 < np.abs(x).max() < 1


def test_positions_with_the_same_time_are_collected():
    c = Together()
    assert (
        c.feed(1.0, "a", 1) is None
        and c.feed(1.0, "b", 2) is None
        and c.feed(1.02, "b", 3) == (1.0, {"a": 1, "b": 2})
        and c.feed(1.04, "a", 4) == (1.02, {"b": 3})
    )


def test_signals_mute_and_quiet_hall():
    m = Mixer(ambient=0.25, volume=0.6)
    loud = lambda k: np.sqrt((np.concatenate([m.block(480) for _ in range(k)]) ** 2).mean())
    quiet = loud(200)
    assert 0 < quiet < 0.006  # the hall is there, but you hardly hear it
    m.play("done")
    assert loud(60) > 2 * quiet
    loud(200)
    m.speeds = [10] * 4
    loud(50)
    m.volume = 0.0
    loud(100)
    assert loud(20) < 1e-3
