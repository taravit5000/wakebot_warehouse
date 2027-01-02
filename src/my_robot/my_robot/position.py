"""Given: where the robot is, seen from the place where your program started. Most of the programs here use it."""

import math


class Position:
    """x: metres ahead, y: metres to the left, turn: radians to the left."""

    def __init__(self):
        self.start = None
        self.x = self.y = self.turn = 0.0

    def update(self, odometry):
        """Call this with every message from the topic odom."""
        p, q = odometry.pose.pose.position, odometry.pose.pose.orientation
        turn = 2 * math.atan2(q.z, q.w)  # the robot only turns on the floor, so this short form is enough
        if self.start is None:
            self.start = p.x, p.y, turn
        x0, y0, turn0 = self.start
        dx, dy = p.x - x0, p.y - y0
        self.x = math.cos(turn0) * dx + math.sin(turn0) * dy
        self.y = -math.sin(turn0) * dx + math.cos(turn0) * dy
        self.turn = math.remainder(turn - turn0, 2 * math.pi)
