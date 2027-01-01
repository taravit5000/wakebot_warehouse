"""Finds a way around things that stand on the line. Only geometry, no ROS in here, so it is easy to test.

The robot follows the line, but it may drive beside it. For every distance to the left or right we ask two questions:
how far could I drive there before I touch something, and can I slide over to it from here?
"""

import math

import numpy as np

HALF, NOSE = 0.19, 0.20  # m, from the middle of the robot to its side and to its front
SPACE = 0.05  # m, room that stays free on both sides
SIDES = np.arange(-14, 15) * 0.05  # m to the left of the line
BRAKE = 1.0, 1.0, 5.0  # m/s2 and rad/s2: we count with these brakes. The real ones are better (program drive in wakebot_description)
AHEAD = 13  # points of the line, 10 cm apart: this far the robot looks ahead


def gap(points):
    """How far these points are from the robot (m). They are given in the frame of the robot. Less than 0: inside of it."""
    return np.maximum(abs(points[:, 0]) - NOSE, abs(points[:, 1]) - HALF)


def careful(points, v, speed, room=0.02):
    """The last check of every command, whatever the plan says. The robot follows it for a moment and then brakes:
    would it come closer than 2 cm to something? Then it does not turn, drives slower, or only straight, or stands still.
    points: what the lidar sees. v: the command, speed: how fast the robot is now. Both forward, left (m/s), turn (rad/s).
    """
    here = gap(points) if len(points) else [9.0]
    if min(here) > 0.5:
        return v
    v, most = np.array(v), np.array(BRAKE) * 0.05
    for part in ((1, 1, 1), (1, 1, 0), (0.5, 0.5, 0), (0.25, 0.25, 0), (1, 0, 0), (0, 1, 0), (0, 0, 0.5)):
        now, x, y, a = np.array(speed), 0.0, 0.0, 0.0
        for step in range(20):
            if step:  # the command needs a moment until the wheels hear it
                now = now + np.clip((v * part if step < 4 else 0) - now, -most, most)
            c, s = math.cos(a), math.sin(a)
            x, y, a = (
                x + 0.05 * (c * now[0] - s * now[1]),
                y + 0.05 * (s * now[0] + c * now[1]),
                a + 0.05 * now[2],
            )
            c, s = math.cos(a), math.sin(a)
            there = gap((points - [x, y]) @ np.array([[c, -s], [s, c]]))
            if ((there < room) & (there < here - 0.002)).any():
                break
            if step > 4 and not now.any():
                return list(v * part)
    return [0.0, 0.0, 0.0]


class Line:
    """The next piece of the line, and everything that the lidar sees near it."""

    def __init__(self, way, points, robot):
        """way: the next points of the line, 10 cm apart, the nearest one first. points: what the lidar sees.
        robot: its position (x, y, turn). All in the hall, in metres and rad."""
        self.way = np.array(way[: AHEAD + 1], float)
        step = np.gradient(self.way, axis=0)
        self.along = step / np.linalg.norm(step, axis=1, keepdims=True).clip(1e-6)
        self.left = self.along[:, ::-1] * [-1, 1]
        # the first point is exactly next to the robot, and the robot is this far to the left of it
        at, self.now = [float((np.array(robot[:2]) - self.way[0]) @ q[0]) for q in (self.along, self.left)]
        self.way[0] += at * self.along[0]
        self.far = np.maximum(0.1 * np.arange(len(self.way)) - at, 0)
        self.far[0] = 0
        self.turn = robot[2] - np.arctan2(*self.along[0][::-1])  # against the line
        more = abs(np.cos(self.turn)) + abs(np.sin(self.turn))  # a turned square needs more room
        self.half, self.nose = HALF * more, NOSE * more
        d = points[None] - self.way[:, None]  # every thing, seen from every point of the line
        self.u = (d * self.along[:, None]).sum(2)
        self.v = (d * self.left[:, None]).sum(2)

    def straight(self):
        """How far the robot has to turn until it stands straight on the line, whichever side is in front (rad)."""
        return float(np.round(self.turn / (np.pi / 2)) * np.pi / 2 - self.turn)

    def free(self, side, space=SPACE, here=False):
        """How far the robot could drive, this much beside the line, before it is 3 cm away from something (m).
        here: it is there already. Then things next to it and behind it do not count."""
        reach = self.nose + 0.03
        touch = (abs(self.u) < reach) & (abs(self.v - side) < self.half + space)
        if here:
            touch &= self.u[0] > self.nose - 0.03
        i = int(np.argmax(touch.any(1)))
        if not touch[i].any():
            return 0.1 * len(self.way)
        return float(max(0.0, self.far[i] + self.u[i][touch[i]].min() - reach))

    def slide(self, side):
        """Is there room to slide over to this side, without driving forward? Only the side that goes first counts."""
        way = 1 if side > self.now else -1
        gap = (self.v[0] - self.now) * way - self.half
        return not (
            (abs(self.u[0]) < self.nose + 0.03) & (gap > 0) & (gap < abs(side - self.now) + 0.03)
        ).any()

    def best(self, before):
        """The best distance from the line. before: the last choice, so that the robot does not change its mind all the time."""

        def cost(s):
            # the lidar is not exact: be kind to the last choice
            free = self.free(s, SPACE - 0.02 if abs(s - before) < 0.01 else SPACE)
            blocked = 0 if free > 0.95 else 3 - free  # half a way is no way: then wait near the line
            return abs(s) + 0.6 * abs(s - before) + blocked + (0 if self.slide(s) else 5)

        return float(min(SIDES, key=cost))
