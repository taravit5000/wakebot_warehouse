"""Soft light and shade for everything that never moves.

It is calculated once, when a map is built, and painted into the colours. So shelves look deep and boxes stand firmly on the floor,
and the computer has no extra work while the robot drives.

How: the hall is filled with small cubes of 4 cm. A cube is 1 inside a shelf or a box, and 0 in the air. For every point we ask:
  1. how much of the room can it see?   We look along 7 cones. Corners and narrow places see little, so they are dark.
  2. which lamps can it see?            We walk from the point to the lamp. Behind a shelf is shade.
"""

import math

import cv2
import numpy as np

CELL = 0.04  # m, size of one cube
TOP = 2.48  # m, nothing important stands higher
UNDER = 8  # layers of floor below zero
PAD = 6  # empty cubes around the hall
LEVELS = 8  # a picture with a pattern is stored in this many brightnesses
DARKEST = 0.10


def brightness(level):
    """Brightness of a stored picture, level 0 (dark) to LEVELS - 1 (full)."""
    return DARKEST + (1 - DARKEST) * level / (LEVELS - 1)


def _blur(a, sigma):
    k = 2 * int(math.ceil(2.2 * sigma)) + 1
    out = np.empty_like(a)
    for i in range(len(a)):
        out[i] = cv2.GaussianBlur(a[i], (k, k), sigma, borderType=cv2.BORDER_REPLICATE)
    flat = cv2.GaussianBlur(out.reshape(len(a), -1), (1, k), 0, sigmaY=sigma, borderType=cv2.BORDER_REPLICATE)
    return flat.reshape(a.shape)


class Shade:
    """blocks: (x, y, z bottom, length, width, height, turn) of everything solid. lamps: (x, y) of the lamps that are on."""

    STEPS = (
        (0.10, 1.0),
        (0.20, 1.8),
        (0.38, 3.2),
        (0.70, 5.5),
        (1.20, 9.0),
    )  # m along a cone, and its width in cubes
    SUN = np.array([-0.20, -0.28, 0.94]) / np.linalg.norm([0.20, 0.28, 0.94])  # the way to the day light

    def __init__(self, bounds, blocks, lamps, lamp_height, night):
        x0, y0, x1, y1 = bounds
        self.origin = np.array([x0 - PAD * CELL, y0 - PAD * CELL, -UNDER * CELL])
        nx, ny = (int(math.ceil(v / CELL)) + 2 * PAD for v in (x1 - x0, y1 - y0))
        nz = int(TOP / CELL) + UNDER
        self.lamps, self.lamp_height, self.night = lamps, lamp_height, night
        full = np.zeros((nz, ny, nx), "f4")
        full[:UNDER] = 1
        for x, y, z, a, b, h, turn in blocks:
            c, s = abs(math.cos(turn)), abs(math.sin(turn))
            w, d = a * c + b * s, a * s + b * c
            cut = []
            for middle, size, start, n in (
                (z + h / 2, h, -UNDER * CELL, nz),
                (y, d, self.origin[1], ny),
                (x, w, self.origin[0], nx),
            ):
                i, j = (middle - size / 2 - start) / CELL, (middle + size / 2 - start) / CELL
                i, j = int(math.ceil(i - 0.5)), int(math.ceil(j - 0.5))
                if j <= i:  # thinner than a cube: still one cube
                    i = int((middle - start) / CELL)
                    j = i + 1
                cut.append(slice(max(0, i), max(0, min(n, j))))
            full[tuple(cut)] = 1
        self.full = full > 0.5
        self.soft = [_blur(full, width) for _, width in self.STEPS]
        L = np.array(lamps, float)
        self.usual = (1 / (6 + ((L - L.mean(0)) ** 2).sum(1))).sum()  # in the middle of the hall

    # ---- the two questions ----
    def _read(self, field, P):
        """The value between the cubes at every point."""
        q = (P - self.origin) / CELL - 0.5
        i = np.floor(q).astype(np.int32)
        f = (q - i).astype("f4")
        nz, ny, nx = field.shape
        x0, y0, z0 = (np.clip(i[:, k], 0, n - 1) for k, n in enumerate((nx, ny, nz)))
        x1, y1, z1 = (np.clip(i[:, k] + 1, 0, n - 1) for k, n in enumerate((nx, ny, nz)))
        flat, a, b, c = field.ravel(), f[:, 0], f[:, 1], f[:, 2]
        row = lambda z, y: flat[(z * ny + y) * nx + x0] * (1 - a) + flat[(z * ny + y) * nx + x1] * a
        low = row(z0, y0) * (1 - b) + row(z0, y1) * b
        return low * (1 - c) + (row(z1, y0) * (1 - b) + row(z1, y1) * b) * c

    def open_room(self, P, N):
        """1: sees the whole room. 0: closed in."""
        side = np.where(abs(N[:, 2:]) > 0.7, [[1.0, 0, 0]], [[0, 0, 1.0]])
        a = np.cross(N, side)
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        b = np.cross(N, a)
        total = np.zeros(len(P), "f4")
        for k in range(7):
            t = math.radians(60 * k)
            way = N if k == 6 else 0.5 * N + 0.866 * (math.cos(t) * a + math.sin(t) * b)
            free = np.ones(len(P), "f4")
            for (far, _), field in zip(self.STEPS, self.soft):
                free *= 1 - np.clip(1.25 * self._read(field, P + N * 0.05 + way * far) - 0.06, 0, 1)
            total += free * (0.25 if k == 6 else 0.125)
        return total

    def sees(self, P, N, way, far):
        """Does the straight way from every point stay free? way: one direction, or one for each point."""
        way = np.broadcast_to(way, P.shape)
        free = np.ones(len(P), bool)
        n = np.array(self.full.shape)[::-1]
        start, step = P + N * 0.055, 0.045
        reach = np.where(way[:, 2] > 0.02, (TOP - 0.7 - start[:, 2]) / np.maximum(way[:, 2], 0.02), far)
        for k in range(1, int(far / step)):
            todo = np.flatnonzero(free & (reach > k * step))
            if not len(todo):
                break
            j = ((start[todo] + way[todo] * k * step - self.origin) / CELL).astype(int)
            inside = ((j >= 0) & (j < n)).all(1)
            j = np.clip(j, 0, n - 1)
            free[todo[inside & self.full[j[:, 2], j[:, 1], j[:, 0]]]] = False
        return free

    # ---- the answer ----
    def __call__(self, P, N):
        """Brightness of every point (0 to 1), compared with a point that stands free."""
        P, N = np.asarray(P, "f8"), np.asarray(N, "f8")
        out = np.empty(len(P))
        for i in range(0, len(P), 100000):
            s = slice(i, i + 100000)
            out[s] = self._light(P[s], N[s])
        return out

    def _light(self, P, N):
        room = self.open_room(P, N)
        if not self.night:
            ambient, sun = 0.62, 0.55
            seen, turns = np.zeros(len(P)), 6
            a = np.cross(self.SUN, [0, 0, 1.0])
            a /= np.linalg.norm(a)
            b = np.cross(self.SUN, a)
            for k in range(turns):  # the light comes from a wide window, so the shadow has soft edges
                t = 2 * math.pi * k / turns
                way = self.SUN + 0.20 * (0.45 + 0.55 * (k % 2)) * (math.cos(t) * a + math.sin(t) * b)
                seen += self.sees(P, N, way / np.linalg.norm(way), 2.2) / turns
            front = np.clip(N @ self.SUN, 0, 1)
            return (ambient * room * self.lamplight(P) + sun * front * seen) / (ambient + sun * front)
        ambient = 0.20
        total, seen = np.full(len(P), ambient), ambient * room
        for x, y in self.lamps:
            way = np.array([x, y, self.lamp_height]) - P
            d = np.linalg.norm(way, axis=1)
            way /= d[:, None]
            power = np.clip((N * way).sum(1), 0, 1) / (0.45 + 0.12 * d + 0.10 * d * d)
            total = total + power
            near = np.flatnonzero(power > 0.01)
            if len(near):
                seen[near] += power[near] * self.sees(P[near], N[near], way[near], 5.0)
        return seen / total

    def lamplight(self, P):
        """Under the rows of lamps it is brighter than near the walls."""
        total = np.zeros(len(P))
        for x, y in self.lamps:
            total += 1 / (6 + (P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2)
        return 0.62 + 0.38 * np.minimum(1, total / self.usual)

    # ---- flat pictures: the floor and the walls ----
    def picture(self, corner, right, up, width, height, cell=CELL):
        """Brightness of a flat surface as a small picture, bottom row first."""
        nx, ny = max(2, int(width / cell)), max(2, int(height / cell))
        u, v = np.meshgrid((np.arange(nx) + 0.5) / nx * width, (np.arange(ny) + 0.5) / ny * height)
        right, up = np.array(right, float), np.array(up, float)
        P = np.array(corner, float) + u.reshape(-1, 1) * right + v.reshape(-1, 1) * up
        N = np.broadcast_to(np.cross(right, up), P.shape)
        return self(P, N).reshape(ny, nx).astype("f4")
