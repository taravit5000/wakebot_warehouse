"""Finds the shortest way along the guide line. No ROS in here."""

import heapq
import math


class Route:
    """All points of the line, 10 cm apart, and which points are neighbours. It does not know which aisles are closed:
    the robot has to find that out, and then calls block()."""

    def __init__(self, scene, step=0.10):
        self.links, self.shut, ends = {}, set(), []
        for line in scene["lines"]:
            P = [tuple(p) for p in line["points"]]
            if line["name"] == "deck":
                deck = next(z for z in scene["zones"] if z["kind"] == "inspection")
                P += [
                    (P[-1][0], deck["y"] + 0.3),
                    (P[-1][0] + 0.3, deck["y"]),
                    (deck["goal"][0] + 0.2, deck["y"]),
                ]
            last = None
            for a, b in zip(P, P[1:]):
                n = max(1, round(math.dist(a, b) / step))
                for i in range(n + 1):
                    q = (round(a[0] + (b[0] - a[0]) * i / n, 3), round(a[1] + (b[1] - a[1]) * i / n, 3))
                    if last and last != q:
                        self.link(last, q)
                    last = q
            ends += [P[0], P[-1]]
        nodes = list(self.links)
        for e in ends:  # join the lines where they touch
            near = sorted(nodes, key=lambda n: math.dist(n, e))[:6]
            for a in near:
                for b in near:
                    if a != b and math.dist(a, b) < 0.13:
                        self.link(a, b)

    def link(self, a, b):
        self.links.setdefault(a, set()).add(b)
        self.links.setdefault(b, set()).add(a)

    def block(self, p, size=0.45):
        """Something stands on the line here: find another way."""
        self.shut |= {n for n in self.links if math.dist(n, p) < size}

    def nearest(self, p):
        return min((n for n in self.links if n not in self.shut), key=lambda n: math.dist(n, p))

    def search(self, start):
        """The shortest distance from start to every point of the line, and the point before it."""
        a = self.nearest(start)
        best, before, queue = {a: 0.0}, {}, [(0.0, a)]
        while queue:
            d, n = heapq.heappop(queue)
            if d > best[n]:
                continue
            for m in self.links[n]:
                if m in self.shut:
                    continue
                e = d + math.dist(n, m)
                if e < best.get(m, 1e9):
                    best[m], before[m] = e, n
                    heapq.heappush(queue, (e, m))
        return best, before

    def way(self, start, goal):
        """Points from start to goal, or None if there is no way."""
        best, before = self.search(start)
        n = self.nearest(goal)
        if n not in best:
            return None
        out = [n]
        while n in before:
            n = before[n]
            out.append(n)
        return out[::-1]
