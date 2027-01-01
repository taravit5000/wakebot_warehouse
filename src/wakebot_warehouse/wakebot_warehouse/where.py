"""Finds the position of the robot: compares what the lidar sees with the floor plan. No ROS in here.

The floor plan has only things that never move: walls, shelves, tables, the charger. Carts, loose boxes and barriers are not in it.
That is how it is in a real warehouse too.

How it works: we make a picture of the floor in which every dot knows how far away the nearest wall or shelf is. When the position is
right, all lidar points lie on walls and shelves, so all distances are small. When they are not small, the picture also tells in which
direction we have to move and turn. (Name of this method: scan matching with a distance field.)
"""

import math

import cv2
import numpy as np

LIDAR_HEIGHT = 0.166  # m
CELL = 0.025  # m, size of one dot
FAR = 0.60  # m, larger distances do not matter
SHELF_FRONT = 0.205  # m from the middle of a shelf: boxes and posts are there, on average


def points_of(ranges, angle_min, step, reach=12.0, every=1):
    """A lidar scan as points in the frame of the robot: x forward, y left."""
    r = np.asarray(ranges, "f8")[::every]
    a = angle_min + np.arange(len(r)) * step * every
    ok = np.isfinite(r) & (r > 0.12) & (r < reach)
    r, a = r[ok], a[ok]
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


def moved(pose, P):
    """Points of the robot frame in the frame of the hall."""
    c, s = math.cos(pose[2]), math.sin(pose[2])
    return P @ np.array([[c, s], [-s, c]]) + pose[:2]


class Plan:
    def __init__(self, scene):
        x0, y0, x1, y1 = scene["bounds"]
        self.x0, self.y0 = x0 - 0.5, y0 - 0.5
        w, h = int((x1 - x0 + 1) / CELL), int((y1 - y0 + 1) / CELL)
        lines, solid = np.full((h, w), 255, "u1"), np.zeros((h, w), "u1")
        for f in scene["fixed"]:
            a, b, high = f["size"]
            if f["z"] > LIDAR_HEIGHT or f["z"] + high < LIDAR_HEIGHT or f["name"].startswith("barrier"):
                continue
            if f["name"].startswith("rack"):
                a = min(a, 2 * SHELF_FRONT)
            c, s = math.cos(f["yaw"]), math.sin(f["yaw"])
            P = [
                (f["x"] + u * c - v * s, f["y"] + u * s + v * c)
                for u, v in ((-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2))
            ]
            P = np.int32([[(x - self.x0) / CELL * 16, (y - self.y0) / CELL * 16] for x, y in P])
            cv2.polylines(lines, [P], True, 0, 1, shift=4)
            cv2.fillPoly(solid, [P], 1, shift=4)
        self.far = np.minimum(cv2.distanceTransform(lines, cv2.DIST_L2, 5) * CELL, FAR).astype("f4")
        self.gy, self.gx = np.gradient(cv2.GaussianBlur(self.far, (0, 0), 1.0), CELL)
        room = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5) * CELL
        n = int(0.20 / CELL)
        i, j = np.nonzero(room[::n, ::n] > 0.25)
        inside = (
            (self.x0 + j * 0.2 > x0)
            & (self.x0 + j * 0.2 < x1)
            & (self.y0 + i * 0.2 > y0)
            & (self.y0 + i * 0.2 < y1)
        )
        self.places = np.stack([self.x0 + j * 0.2, self.y0 + i * 0.2], 1)[inside]  # where a robot could stand

    def look(self, field, P, outside):
        i = ((P[..., 1] - self.y0) / CELL).astype(int)
        j = ((P[..., 0] - self.x0) / CELL).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < field.shape[0]) & (j < field.shape[1])
        return np.where(ok, field[np.where(ok, i, 0), np.where(ok, j, 0)], outside)

    def match(self, pose, P):
        """How well do the points fit? 1: every point lies on a wall or a shelf."""
        d = self.look(self.far, moved(pose, P), FAR)
        return float(np.exp(-((d / 0.10) ** 2)).mean())

    def fit(self, pose, P, rounds=8, reach=0.35, calm=0.01):
        """Moves and turns the position so that the points fit better. Returns (position, how many points helped).

        calm: in a direction where there is nothing to see, stay with the old position."""
        x, y, a = pose
        used = 0
        for _ in range(rounds):
            Q = moved((x, y, a), P)
            d = self.look(self.far, Q, FAR)
            k = d < reach
            used = int(k.sum())
            if used < 20:
                return pose, 0
            Q, d = Q[k], d[k]
            gx, gy = self.look(self.gx, Q, 0), self.look(self.gy, Q, 0)
            J = np.stack([gx, gy, gy * (Q[:, 0] - x) - gx * (Q[:, 1] - y)], 1)
            w = 1 / (1 + (d / 0.07) ** 2)  # points that do not fit at all (a cart, a box) count less
            A = (J * w[:, None]).T @ J / used + np.diag([calm, calm, calm])
            step = -np.linalg.solve(A, (J * w[:, None]).T @ d / used)
            x, y, a = x + step[0], y + step[1], a + step[2]
            if abs(step).max() < 1e-4:
                break
        better = (x, y, math.atan2(math.sin(a), math.cos(a)))
        return (better, used) if self.match(better, P) >= self.match(pose, P) else (pose, used)

    def find(self, P, near=None):
        """Searches the whole hall, without any idea where the robot is. Returns (position, how well it fits, the second best place).

        near: a hint. When two places look the same, the one near the hint wins."""
        pick = P[np.linspace(0, len(P) - 1, min(60, len(P))).astype(int)]
        best = []
        for a in np.arange(0, 2 * math.pi, math.radians(7.5)):
            c, s = math.cos(a), math.sin(a)
            Q = pick @ np.array([[c, s], [-s, c]])
            d = self.look(self.far, self.places[:, None] + Q[None], FAR)
            score = np.maximum(0, 1 - d / 0.30).mean(1)
            for k in np.argpartition(-score, 6)[:6]:
                best.append((score[k], *self.places[k], a))
        best.sort(reverse=True)
        fits = [self.fit((x, y, a), P, 25, 0.5, 0.002)[0] for _, x, y, a in best[:40]]
        hint = lambda q: 0.05 * math.exp(-math.dist(q[:2], near[:2])) if near else 0
        found = []
        for score, pose in sorted(((self.match(q, P) + hint(q), q) for q in fits), reverse=True):
            if not any(
                math.dist(pose[:2], q[:2]) < 0.4 and math.cos(pose[2] - q[2]) > 0.95 for _, q in found
            ):
                found.append((score, pose))
        sharp = []
        for score, (x, y, a) in found[:4]:  # look closer around the best places
            around = [
                (x + u, y + v, a + w)
                for u in np.arange(-0.24, 0.25, 0.06)
                for v in np.arange(-0.24, 0.25, 0.06)
                for w in (-0.05, 0, 0.05)
            ]
            pose, _ = self.fit(max(around, key=lambda q: self.match(q, P)), P, 12, 0.25, 0.002)
            sharp.append(max((score, (x, y, a)), (self.match(pose, P) + hint(pose), pose)))
        sharp.sort(reverse=True)
        return sharp[0][1], sharp[0][0], (sharp[1] if len(sharp) > 1 else None)
