"""Collects simple 3D shapes and writes them as OBJ files, one file for each material. Only needs numpy."""

import math
import random

import numpy as np

from .shade import DARKEST, LEVELS


class Shapes:
    """place: function (x, y, z) -> (x, y, z) that puts drawing coordinates into the world."""

    def __init__(self, place=lambda x, y, z: (x, y, z), seed=1):
        self.place, self.parts, self.rng = place, {}, random.Random(seed)
        self.blocks = []  # every solid box: x, y, z bottom, length, width, height, turn. For the shade.

    def face(self, mat, pts, uv=None, normals=None):
        """A flat polygon, seen from the side where its points run counter-clockwise."""
        P = [self.place(*p) for p in pts]
        a = np.array(P)
        if normals is None:
            n = np.zeros(3)
            for i in range(len(P)):
                p, q = a[i], a[(i + 1) % len(P)]
                n += np.cross(p, q)  # Newell
            n = n / (np.linalg.norm(n) or 1)
            N = [tuple(n)] * len(P)
        else:
            o = np.array(self.place(0, 0, 0))
            N = [tuple(np.array(self.place(*n)) - o) for n in normals]
        self.parts.setdefault(mat, []).append((P, uv or [(0, 0)] * len(P), N))

    def box(self, x, y, z, a, b, h, mat, rot=0.0, bevel=0.0, tile=0.5):
        """x, y centre, z bottom, a along x, b along y, h high. tile: metres for one picture tile."""
        c, s = math.cos(rot), math.sin(rot)
        self.blocks.append((x, y, z, a, b, h, rot))
        k = min(bevel, min(a, b, h) * 0.3)
        A, B = a / 2, b / 2
        o1, o2 = self.rng.random(), self.rng.random()
        T = lambda u, v, w: (x + u * c - v * s, y + u * s + v * c, z + w)

        def side(pts, f):
            self.face(mat, [T(*p) for p in pts], [(f(p)[0] / tile + o1, f(p)[1] / tile + o2) for p in pts])

        i, j, l, m = A - k, B - k, k, h - k
        side([(-i, -j, h), (i, -j, h), (i, j, h), (-i, j, h)], lambda p: (p[0], p[1]))
        side([(-i, j, 0), (i, j, 0), (i, -j, 0), (-i, -j, 0)], lambda p: (p[0], p[1]))
        side([(-i, -B, l), (i, -B, l), (i, -B, m), (-i, -B, m)], lambda p: (p[0], p[2]))
        side([(i, B, l), (-i, B, l), (-i, B, m), (i, B, m)], lambda p: (p[0], p[2]))
        side([(A, -j, l), (A, j, l), (A, j, m), (A, -j, m)], lambda p: (p[1], p[2]))
        side([(-A, j, l), (-A, -j, l), (-A, -j, m), (-A, j, m)], lambda p: (p[1], p[2]))
        if not k:
            return
        g = lambda p: (p[0] + p[1], p[2])
        for q in (-1, 1):
            E = [(-i, q * B, m), (i, q * B, m), (i, q * j, h), (-i, q * j, h)]
            side(E if q < 0 else E[::-1], g)
            E = [(-i, q * j, 0), (i, q * j, 0), (i, q * B, l), (-i, q * B, l)]
            side(E if q < 0 else E[::-1], g)
            E = [(q * A, -j, m), (q * A, j, m), (q * i, j, h), (q * i, -j, h)]
            side(E if q > 0 else E[::-1], g)
            E = [(q * i, -j, 0), (q * i, j, 0), (q * A, j, l), (q * A, -j, l)]
            side(E if q > 0 else E[::-1], g)
            for r in (-1, 1):
                E = [(q * i, r * B, l), (q * A, r * j, l), (q * A, r * j, m), (q * i, r * B, m)]
                side(E if q * r < 0 else E[::-1], g)
                E = [(q * i, r * B, m), (q * A, r * j, m), (q * i, r * j, h)]
                side(E if q * r < 0 else E[::-1], g)
                E = [(q * i, r * B, l), (q * i, r * j, 0), (q * A, r * j, l)]
                side(E if q * r < 0 else E[::-1], g)

    def bar(self, p, q, w, d, mat, tile=0.5):
        """A straight bar from p to q, w by d thick."""
        p, q = np.array(p, float), np.array(q, float)
        L = np.linalg.norm(q - p)
        t = (q - p) / L
        up = np.array([0, 0, 1.0]) if abs(t[2]) < 0.95 else np.array([1.0, 0, 0])
        u = np.cross(up, t)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        R = [[tuple(e + u * i * w / 2 + v * j * d / 2) for i, j in C] for e in (p, q)]
        for i in range(4):
            j = (i + 1) % 4
            self.face(
                mat,
                [R[0][i], R[0][j], R[1][j], R[1][i]],
                [(0, 0), (w / tile, 0), (w / tile, L / tile), (0, L / tile)],
            )
        self.face(mat, R[0][::-1])
        self.face(mat, R[1])

    def round(self, x, y, z, rings, mat, seg=32, caps=True):
        """A turned shape around the vertical. rings: [(radius, height)] from bottom to top."""
        ang = [2 * math.pi * i / seg for i in range(seg + 1)]
        H = rings[-1][1] or 1
        for (r0, h0), (r1, h1) in zip(rings, rings[1:]):
            sl = math.atan2(r0 - r1, h1 - h0) if (h1 != h0 or r0 != r1) else 0
            for a, b in zip(ang, ang[1:]):
                n = lambda t: (math.cos(t) * math.cos(sl), math.sin(t) * math.cos(sl), math.sin(sl))
                P = [
                    (x + r0 * math.cos(a), y + r0 * math.sin(a), z + h0),
                    (x + r0 * math.cos(b), y + r0 * math.sin(b), z + h0),
                    (x + r1 * math.cos(b), y + r1 * math.sin(b), z + h1),
                    (x + r1 * math.cos(a), y + r1 * math.sin(a), z + h1),
                ]
                self.face(
                    mat,
                    P,
                    [(a / 6.2832, h0 / H), (b / 6.2832, h0 / H), (b / 6.2832, h1 / H), (a / 6.2832, h1 / H)],
                    [n(a), n(b), n(b), n(a)],
                )
        if caps:
            for (r, h), d in ((rings[0], -1), (rings[-1], 1)):
                if r > 1e-6:
                    self.face(
                        mat,
                        [(x + r * math.cos(t), y + r * math.sin(t), z + h) for t in ang[:-1]][::d],
                        [(0.5 + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t)) for t in ang[:-1]][::d],
                    )

    def ball(self, x, y, z, r, mat, seg=32):
        R = [(r * math.sin(math.pi * i / 16), r - r * math.cos(math.pi * i / 16)) for i in range(17)]
        ang = [2 * math.pi * i / seg for i in range(seg + 1)]
        for i in range(16):
            for a, b in zip(ang, ang[1:]):
                P = [
                    (R[i][0] * math.cos(a), R[i][0] * math.sin(a), R[i][1]),
                    (R[i][0] * math.cos(b), R[i][0] * math.sin(b), R[i][1]),
                    (R[i + 1][0] * math.cos(b), R[i + 1][0] * math.sin(b), R[i + 1][1]),
                    (R[i + 1][0] * math.cos(a), R[i + 1][0] * math.sin(a), R[i + 1][1]),
                ]
                U = [
                    (a / 6.2832, i / 16),
                    (b / 6.2832, i / 16),
                    (b / 6.2832, (i + 1) / 16),
                    (a / 6.2832, (i + 1) / 16),
                ]
                self.face(
                    mat,
                    [(x + p[0], y + p[1], z + p[2]) for p in P],
                    U,
                    [(p[0] / r, p[1] / r, (p[2] - r) / r) for p in P],
                )

    def sign(self, x, y, z, w, h, mat, normal=(0, 0, 1), up=None, uv=(0, 0, 1, 1)):
        """A flat picture with its middle at x, y, z. uv: part of the picture (left, bottom, right, top)."""
        n = np.array(normal, float)
        n /= np.linalg.norm(n)
        up = np.array(up if up is not None else ((0, 1, 0) if abs(n[2]) > 0.9 else (0, 0, 1)), float)
        r = np.cross(up, n)
        r /= np.linalg.norm(r)
        u = np.cross(n, r)
        c = np.array([x, y, z])
        self.face(
            mat,
            [
                tuple(c - r * w / 2 - u * h / 2),
                tuple(c + r * w / 2 - u * h / 2),
                tuple(c + r * w / 2 + u * h / 2),
                tuple(c - r * w / 2 + u * h / 2),
            ],
            [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])],
        )

    def strip(self, pts, w, mat, z, closed=False):
        """A painted line on the floor through these points."""
        n = len(pts)
        E = []
        for i, (x, y) in enumerate(pts):
            a = pts[(i - 1) % n] if closed or i else pts[0]
            b = pts[(i + 1) % n] if closed or i < n - 1 else pts[-1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1
            k = 1.0
            if closed:
                p, q = pts[i - 1], pts[(i + 1) % n]
                c = ((x - p[0]) * (q[0] - x) + (y - p[1]) * (q[1] - y)) / (
                    math.hypot(x - p[0], y - p[1]) * math.hypot(q[0] - x, q[1] - y)
                )
                k = 1 / math.sqrt(max(0.2, (1 + c) / 2))
            E.append(
                (
                    (x - dy / L * w / 2 * k, y + dx / L * w / 2 * k, z),
                    (x + dy / L * w / 2 * k, y - dx / L * w / 2 * k, z),
                )
            )
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            self.face(mat, [E[i][1], E[j][1], E[j][0], E[i][0]])

    def cut(self, faces, shade, step=0.35, small=0.035):
        """Cuts long faces into pieces, but only where the light really changes. Returns [(corners, uv, normals, light)]."""
        plans, P, N = [], [], []
        for corners, uv, normals in faces:
            c, k, turn = np.array(corners), 1, False
            if len(c) == 4:
                a, b = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
                turn = b > a
                k = min(80, max(1, math.ceil(max(a, b) / step)))
            if k > 1:  # points along both long edges
                i = (0, 3, 1, 2) if turn else (0, 1, 3, 2)
                t = np.linspace(0, 1, k + 1)[:, None]
                P += [c[i[0]] + (c[i[1]] - c[i[0]]) * t, c[i[2]] + (c[i[3]] - c[i[2]]) * t]
                N += [np.repeat([normals[0]], 2 * (k + 1), 0)]
                plans.append((k, i))
            else:
                P.append(c)
                N.append(np.array(normals))
                plans.append((1, None))
        light = shade(np.concatenate(P), np.concatenate(N))
        out, at = [], 0
        for (corners, uv, normals), (k, i) in zip(faces, plans):
            if i is None:
                out.append((corners, uv, normals, light[at : at + len(corners)]))
                at += len(corners)
                continue
            one, two = light[at : at + k + 1], light[at + k + 1 : at + 2 * k + 2]
            at += 2 * k + 2
            keep, todo = {0, k}, [(0, k)]
            while todo:
                a, b = todo.pop()
                if b - a < 2:
                    continue
                t = (np.arange(a, b + 1) - a) / (b - a)
                far = np.maximum(
                    abs(one[a : b + 1] - one[a] - (one[b] - one[a]) * t),
                    abs(two[a : b + 1] - two[a] - (two[b] - two[a]) * t),
                )
                m = int(far.argmax())
                if far[m] > small:
                    keep.add(a + m)
                    todo += [(a, a + m), (a + m, b)]
            keep = sorted(keep)
            c, q = np.array(corners), np.array(uv, float)
            point = lambda A, m, n, t: tuple(A[m] + (A[n] - A[m]) * t)
            for a, b in zip(keep, keep[1:]):
                s, t = a / k, b / k
                ring = [
                    (i[0], i[1], s, one[a]),
                    (i[0], i[1], t, one[b]),
                    (i[2], i[3], t, two[b]),
                    (i[2], i[3], s, two[a]),
                ]
                if i[1] == 3:  # keep the front of the face in front
                    ring = [ring[0], ring[3], ring[2], ring[1]]
                out.append(
                    (
                        [point(c, m, n, u) for m, n, u, _ in ring],
                        [point(q, m, n, u) for m, n, u, _ in ring],
                        normals,
                        np.array([v for *_, v in ring]),
                    )
                )
        return out

    def painted(self, mat, how, shade):
        """New picture coordinates, so that everything gets its own light. See shade.py.

        "ramp"    The picture goes from dark (bottom) to bright (top), so every corner can have its own light.
                  Streaks run along the long side of a face, like the grain of wood.
        "bands"   For patterns: the picture stands LEVELS times side by side. One light for each face.
        "middle"  The same, with the pattern in the middle of the face.
        """
        faces, out = self.parts[mat], []
        if how == "ramp":
            for corners, uv, normals, light in (
                self.cut(faces, shade) if shade else [(*f, np.ones(len(f[0]))) for f in faces]
            ):
                q = np.array(uv, float)
                across = q[:, int(np.ptp(q[:, 0]) > np.ptp(q[:, 1]))]
                v = np.clip((light - DARKEST) / (1 - DARKEST), 0, 1) * 0.94 + 0.03
                out.append((corners, list(zip(across, v)), normals))
            return out
        middle = np.array([np.mean(f[0], 0) for f in faces])
        light = shade(middle, np.array([f[2][0] for f in faces])) if shade else np.ones(len(faces))
        band = np.clip(np.round((light - DARKEST) / (1 - DARKEST) * (LEVELS - 1)), 0, LEVELS - 1)
        for (corners, uv, normals), b in zip(faces, band):
            uv = np.array(uv, float)
            low, size = uv.min(0), np.ptp(uv, 0)
            if size[0] > size[1]:  # the long side goes up: there the pattern can repeat
                uv, low, size = uv[:, ::-1], low[::-1], size[::-1]
            fit = min(1.0, 0.96 / max(size[0], 1e-6))
            free = 0.96 - size[0] * fit
            u = 0.02 + (uv[:, 0] - low[0]) * fit + free * (0.5 if how == "middle" else low[0] % 1.0)
            out.append((corners, [((b + a) / LEVELS, v) for a, v in zip(u, uv[:, 1])], normals))
        return out

    def write(self, folder, prefix="", styles={}, shade=None):
        """Writes the OBJ files. Returns {material: file name}. styles: how a material gets its light, see painted()."""
        out = {}
        for mat, faces in self.parts.items():
            if mat in styles:
                faces = self.painted(mat, styles[mat], shade)
            V, U, N, F, k = [], [], [], [], 1
            for P, uv, n in faces:
                V += ["v %.4f %.4f %.4f" % tuple(p) for p in P]
                U += ["vt %.4f %.4f" % tuple(q) for q in uv]
                N += ["vn %.3f %.3f %.3f" % tuple(q) for q in n]
                F += [
                    "f " + " ".join(f"{k + i}/{k + i}/{k + i}" for i in (0, j, j + 1))
                    for j in range(1, len(P) - 1)
                ]
                k += len(P)
            name = f"{prefix}{mat}.obj"
            with open(f"{folder}/{name}", "w") as f:
                f.write("\n".join([f"o {mat}"] + V + U + N + F) + "\n")
            out[mat] = name
        return out
