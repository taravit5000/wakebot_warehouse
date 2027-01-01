"""A flat, fast world without ROS and Gazebo: one tour takes a few seconds.

The robot is the real program (scripts/autopilot), the carts are the real program (scripts/traffic), and the referee is the real one
(missions.py). Only the world is simple: flat shapes, a lidar with 1 cm noise, wheels that need time and are 0.5 % wrong, no cameras.

python src/wakebot_warehouse/test/flat_world.py easy 60           60 tours with two boxes on the line. Prints how they end
python src/wakebot_warehouse/test/flat_world.py medium 60 1       with one box, and the carts drive
"""

import importlib.util
import json
import math
import os
import random
import sys
from importlib.machinery import SourceFileLoader

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.dont_write_bytecode = True  # no __pycache__ next to the programs

from ament_index_python.packages import get_package_share_directory  # noqa: E402
from nav_msgs.msg import Odometry  # noqa: E402
from rclpy.time import Time  # noqa: E402
from sensor_msgs.msg import LaserScan  # noqa: E402
from std_msgs.msg import String  # noqa: E402
from wakebot_warehouse.around import BRAKE  # noqa: E402
from wakebot_warehouse.missions import Missions, load  # noqa: E402
from wakebot_warehouse.products import SIZES  # noqa: E402

MAPS = os.path.join(get_package_share_directory("wakebot_warehouse"), "maps")
ROBOT, CART = (0.388, 0.376), (0.92, 0.56)  # m, length and width
DT, RAYS = 0.05, 360  # s between two decisions, and how many directions the lidar measures
TOURS = dict(easy="A1 A2 A3 B1 B2 B3 Z06", medium="C1 D3 B3 Z06", hard="A2 D3 F1 Z06")


def program(name):
    """One of our programs as a module, so that we can use its rules without starting it."""
    path = os.path.join(HERE, "..", "scripts", name)
    spec = importlib.util.spec_from_loader(name, SourceFileLoader(name, path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def corners(x, y, length, width, yaw):
    c, s, a, b = math.cos(yaw), math.sin(yaw), length / 2, width / 2
    return np.array([(x + u * c - v * s, y + u * s + v * c) for u, v in ((a, b), (-a, b), (-a, -b), (a, -b))])


def touch(a, b):
    """Two shapes touch when no straight line fits between them."""
    for shape in (a, b):
        for p, q in zip(shape, np.roll(shape, -1, 0)):
            n = np.array([q[1] - p[1], p[0] - q[0]])
            if (a @ n).max() < (b @ n).min() or (b @ n).max() < (a @ n).min():
                return False
    return True


def lidar(shapes, pose, rng):
    """Every ray ends at the nearest side of a shape. As the real one: 1 cm noise, blind below 20 cm and above 12 m."""
    a = np.vstack(shapes)
    side = np.vstack([np.roll(s, -1, 0) for s in shapes]) - a
    angle = pose[2] - math.pi + np.arange(RAYS) * 2 * math.pi / RAYS
    dx, dy, (ox, oy) = np.cos(angle)[:, None], np.sin(angle)[:, None], (a - pose[:2]).T
    across = dx * side[:, 1] - dy * side[:, 0]
    across[abs(across) < 1e-9] = 1e-9
    far, along = (ox * side[:, 1] - oy * side[:, 0]) / across, (ox * dy - oy * dx) / across
    r = np.where((far > 0) & (along >= 0) & (along <= 1), far, 99).min(1) + rng.normal(0, 0.01, RAYS)
    return LaserScan(
        angle_min=-math.pi,
        angle_increment=2 * math.pi / RAYS,
        ranges=np.where((r > 0.2) & (r < 12), r, np.inf),
    )


def drive(pose, v):
    """Where a thing is after DT, when it moves with v: forward, left, turn."""
    x, y, a = pose
    c, s = math.cos(a), math.sin(a)
    return x + (v[0] * c - v[1] * s) * DT, y + (v[0] * s + v[1] * c) * DT, a + v[2] * DT


class Radio:
    """Stands in for everything that needs ROS: remembers the last message, knows the time, and says nothing."""

    last, t = None, 0.0

    def now(self):
        return Time(seconds=self.t)

    def publish(self, m):
        self.last = m

    def info(self, _):
        pass

    def get(self, *_):  # nobody has a best time here
        pass

    def offer(self, *_):
        return False


class FlatWorld:
    def __init__(self, name):
        self.scene = load(os.path.join(MAPS, name, "scene.json"))
        self.scene["missions"] = [dict(name="tour", text="", goals=TOURS[name].split())]
        low = [f for f in self.scene["fixed"] if f["z"] < 0.2 < f["z"] + f["size"][2] + 0.08]
        self.fixed = [corners(f["x"], f["y"], *f["size"][:2], f["yaw"]) for f in low]
        self.robot_program, self.cart_program = program("autopilot"), program("traffic")

    def robot(self, radio):
        r = self.robot_program.Autopilot.__new__(self.robot_program.Autopilot)
        r.fast, r.all, r.wheels = 0.55, False, Radio()
        r.words = r.pose = r.camera = r.command = radio
        r.get_clock = r.get_logger = lambda: radio
        r.learn(self.scene)
        return r

    def carts(self, rng):
        """Every cart begins somewhere on its way."""
        t = self.cart_program.Traffic.__new__(self.cart_program.Traffic)
        t.robot, t.routes, t.pose = "robot", {c["name"]: c["points"] for c in self.scene["carts"]}, {}
        t.target, t.waited = dict.fromkeys(t.routes, 1), dict.fromkeys(t.routes, 0.0)
        t.pubs = {n: Radio() for n in t.routes}
        for n, ((x, y), (x2, y2)) in t.routes.items():
            k = rng.uniform(0.3, 1)
            t.pose[n] = x + k * (x2 - x), y + k * (y2 - y), math.atan2(y2 - y, x2 - x)
        return t

    def run(self, boxes=(), seed=0, limit=200, carts=False):
        """boxes: [(x, y, yaw, size)]. Drives one tour. Returns 'ok', 'bump' or 'stuck', and the time in seconds."""
        rng, radio = np.random.default_rng(seed), Radio()
        r, traffic, game = self.robot(radio), self.carts(rng) if carts else None, Missions(self.scene, radio)
        solid = self.fixed + [corners(x, y, *SIZES[s][:2], yaw) for x, y, yaw, s in boxes]
        me, odo, v, want, picture = (
            tuple(self.scene["start"]),
            (0.0, 0.0, 0.0),
            np.zeros(3),
            np.zeros(3),
            None,
        )
        for step in range(int(limit / DT)):
            t, things = step * DT, list(solid)
            radio.t = t
            if traffic:
                traffic.pose["robot"] = me
                traffic.tick()
                for n, wheels in traffic.pubs.items():
                    go = wheels.last.linear if wheels.last else None
                    traffic.pose[n] = drive(traffic.pose[n], (go.x, go.y, 0) if go else (0, 0, 0))
                    things.append(corners(*traffic.pose[n][:2], *CART, traffic.pose[n][2]))
            # the sensors: wheels 20 times per second, lidar 10 times, and its picture comes one step later
            m = Odometry()
            p, q, w = m.pose.pose.position, m.pose.pose.orientation, m.twist.twist
            p.x, p.y, q.z, q.w = odo[0], odo[1], math.sin(odo[2] / 2), math.cos(odo[2] / 2)
            w.linear.x, w.linear.y, w.angular.z = map(float, v)
            r.on_odometry(m)
            if step % 2 == 0:
                picture = lidar(things, me, rng)
            else:
                r.on_scan(picture)
            if step % 4 == 0:
                r.on_state(String(data=json.dumps(game.report())))
            r.tick()
            # the wheels follow the last command, and not at once
            v = v + np.clip(want - v, *(np.array(BRAKE) * DT * [[-1], [1]]))
            if r.wheels.last:
                go = r.wheels.last.twist
                want = np.array([go.linear.x, go.linear.y, go.angular.z])
            me, odo = drive(me, v), drive(odo, v * 1.005)
            body = corners(*me[:2], *ROBOT, me[2])
            if any(np.hypot(*(s.mean(0) - me[:2])) < 2.5 and touch(body, s) for s in things):
                return "bump", t
            game.update(t, *me)
            if game.state == "done":
                return "ok", t
        return "stuck", t


def forgotten(scene, r, count=2, sizes="SM"):
    """Boxes that somebody left on the line: on the road, or in front of an aisle."""
    out, aisles = [], list(scene["aisles"].values())
    while len(out) < count:
        road = r.random() < 0.7
        x = r.uniform(2.2, 9.5) if road else r.choice(aisles)
        y = r.uniform(-0.12, 0.12) if road else r.uniform(1.0, 1.4)
        if all(math.dist((x, y), q[:2]) > 1.5 for q in out):
            out.append((round(x, 2), round(y, 2), round(r.uniform(-1.5, 1.5), 2), r.choice(sizes)))
    return out


if __name__ == "__main__":
    name, tours, count = (sys.argv[1:] + ["easy", "30", "2"][len(sys.argv) - 1 :])[:3]
    world, r, ends = FlatWorld(name), random.Random(1), {}
    carts = len(sys.argv) > 3 and bool(world.scene["carts"])
    print("nothing in the way:", world.run())
    for i in range(int(tours)):
        boxes = forgotten(world.scene, r, int(count))
        end, t = world.run(boxes, seed=i, carts=carts)
        ends[end] = ends.get(end, 0) + 1
        if end != "ok":
            what = "; ".join(f"{s} at {x} {y}, turned {a}" for x, y, a, s in boxes)
            print(f"tour {i}: {end} after {t:.0f} s. {what}")
    print(ends)
