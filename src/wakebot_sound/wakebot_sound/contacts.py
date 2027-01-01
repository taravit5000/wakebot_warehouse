"""Finds out what touches what, only from the positions of things. No ROS in here.

A knock is: two things came closer, and then suddenly stopped coming closer while they touch.
"""

import math


def rect(x, y, yaw, a, b):
    c, s = math.cos(yaw), math.sin(yaw)
    return [
        (x + u * a / 2 * c - v * b / 2 * s, y + u * a / 2 * s + v * b / 2 * c)
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def _seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _inside(p, P):
    return all(
        (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0 for a, b in zip(P, P[1:] + P[:1])
    )


def _overlap(P, Q):
    """Overlap depth of two convex shapes, 0 if they are apart."""
    best = 1e9
    for R in (P, Q):
        for a, b in zip(R, R[1:] + R[:1]):
            nx, ny = b[1] - a[1], a[0] - b[0]
            L = math.hypot(nx, ny)
            p = [(x * nx + y * ny) / L for x, y in P]
            q = [(x * nx + y * ny) / L for x, y in Q]
            o = min(max(p), max(q)) - max(min(p), min(q))
            if o <= 0:
                return 0.0
            best = min(best, o)
    return best


class Together:
    """Every thing sends its own position. This collects the ones with the same time. feed() returns (time, {name: pose}) when a new time starts."""

    def __init__(self):
        self.t, self.poses = None, {}

    def feed(self, t, name, pose):
        out = None
        if self.t is not None and abs(t - self.t) > 1e-6:
            out = (self.t, self.poses)
            self.poses = {}
        self.t = t
        self.poses[name] = pose
        return out


class Thing:
    """shape: ('round', radius) or ('box', length, width). Fixed things have fixed=True."""

    def __init__(self, name, shape, material, x=0.0, y=0.0, yaw=0.0, fixed=False, rolls=False, size=None):
        self.name, self.shape, self.material, self.fixed, self.rolls = name, shape, material, fixed, rolls
        self.reach = shape[1] if shape[0] == "round" else math.hypot(*shape[1:]) / 2
        self.size = size or min(1.2, 2 * self.reach)
        self.speed = 0.0
        self.at(x, y, yaw)

    def at(self, x, y, yaw):
        self.x, self.y, self.yaw = x, y, yaw
        self.corners = rect(x, y, yaw, *self.shape[1:]) if self.shape[0] == "box" else None


def gap(a, b):
    """Distance between two things in metres. Below zero: they overlap."""
    if a.shape[0] == "round" and b.shape[0] == "round":
        return math.hypot(a.x - b.x, a.y - b.y) - a.shape[1] - b.shape[1]
    if a.shape[0] == "round":
        a, b = b, a
    P = a.corners
    E = list(zip(P, P[1:] + P[:1]))
    if b.shape[0] == "round":
        d = min(_seg((b.x, b.y), *e) for e in E)
        return (-d if _inside((b.x, b.y), P) else d) - b.shape[1]
    o = _overlap(P, b.corners)
    if o > 0:
        return -o
    F = list(zip(b.corners, b.corners[1:] + b.corners[:1]))
    return min(min(_seg(p, *f) for p in P for f in F), min(_seg(q, *e) for q in b.corners for e in E))


class Contacts:
    def __init__(self, things, touch=0.012):
        self.things = {t.name: t for t in things}
        self.touch = touch
        self.old = {}
        self.t = None
        self.quiet = {}

    def update(self, t, poses):
        """t in seconds, poses {name: (x, y, yaw)}. Returns the new knocks: [(thing, thing, closing speed in m/s)]."""
        if self.t is not None and t < self.t:
            self.old, self.t, self.quiet = {}, None, {}  # the simulation started again
        dt = None if self.t is None else t - self.t
        if dt is not None and dt < 1e-6:
            return []
        for n, (x, y, yaw) in poses.items():
            q = self.things.get(n)
            if q:
                q.speed = math.hypot(x - q.x, y - q.y) / dt if dt else 0.0
                q.at(x, y, yaw)
        self.t = t
        hits = []
        T = list(self.things.values())
        for i, a in enumerate(T):
            for b in T[i + 1 :]:
                if a.fixed and b.fixed:
                    continue
                k = (a.name, b.name)
                if math.hypot(a.x - b.x, a.y - b.y) > a.reach + b.reach + 0.15:
                    self.old.pop(k, None)
                    continue
                g = gap(a, b)
                was = self.old.get(k)
                closing = (was[0] - g) / dt if was and dt else 0.0
                if (
                    was
                    and was[1] > 0.04
                    and closing < 0.5 * was[1]
                    and g < self.touch + was[1] * dt
                    and t > self.quiet.get(k, -1)
                ):
                    hits.append((a, b, was[1]))
                    self.quiet[k] = t + 0.12
                self.old[k] = (g, closing)
        return hits

    def touching(self, name):
        """Names of the things that touch this one now."""
        return [
            (k[1] if k[0] == name else k[0])
            for k, (g, _) in self.old.items()
            if name in k and g < self.touch / 2
        ]
