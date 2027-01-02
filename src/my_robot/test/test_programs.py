"""The programs must start, also when you have not written anything yet. Run it with: colcon test"""

import importlib
import os

import pytest

HERE = os.path.join(os.path.dirname(__file__), "..", "my_robot")
PROGRAMS = sorted(f[:-3] for f in os.listdir(HERE) if f.endswith(".py") and f not in ("__init__.py", "position.py"))


@pytest.mark.parametrize("name", PROGRAMS)
def test_python_understands_the_file(name):
    assert callable(importlib.import_module(f"my_robot.{name}").main)


def test_the_position_starts_at_zero_and_turns_with_the_robot():
    from my_robot.position import Position
    from nav_msgs.msg import Odometry

    def odom(x, y, z, w):
        m = Odometry()
        m.pose.pose.position.x, m.pose.pose.position.y = x, y
        m.pose.pose.orientation.z, m.pose.pose.orientation.w = z, w
        return m

    p, half = Position(), 2**-0.5
    p.update(odom(3.0, 1.0, half, half))  # the robot looks to the left
    assert (p.x, p.y, p.turn) == (0, 0, 0)
    p.update(odom(3.0, 2.0, 1.0, 0.0))  # 1 m in that direction, and a quarter turn more
    assert (p.x, p.y) == pytest.approx((1.0, 0.0))
    assert p.turn == pytest.approx(1.5708, abs=1e-3)
