"""Builds the 3D warehouse from a layout: shelves, boxes, signs, stations and the building."""

import math
import random

from . import signs
from .layout import (
    BAY,
    DECK,
    LEVELS,
    LINE_WIDTH,
    RACK_DEPTH,
    ROAD_HALF,
    SORT_FIELD,
    ZONE_COLORS,
    Layout,
)
from .products import CRATE, FRICTION, GROUPS, SIZES
from .shapes import Shapes

WALL = 3.7  # height of the hall
RACK_HEIGHT = 1.36
LABEL = (0.150, 0.100)  # width and height of a box label
TAGS = 586  # the AprilTag family 36h11 has numbers 0 to 586. Number 0 is on the charger


class World:
    WALL = WALL

    def __init__(self, settings):
        self.layout = lay = Layout(settings)
        self.s, self.rng = lay.s, random.Random(lay.s["seed"])
        self.main, self.decor = Shapes(seed=1), Shapes(seed=2)  # decor is left out in the LOW graphics preset
        self.fixed, self.moving, self.boxes, self.ground, self.pictures = [], [], [], [], {}
        self.night = self.s["light"] == "night"
        self.lit = []  # signs with a lamp inside, for the night shift

    # ---- small helpers ----
    def solid(self, name, x, y, a, b, h, material="steel", yaw=0.0, z=0.0, bump=True):
        """Something solid: a box for the physics, the map, the sound and the camera. bump: touching it costs time."""
        self.fixed.append(
            dict(
                name=name,
                x=round(x, 4),
                y=round(y, 4),
                yaw=round(yaw, 4),
                size=[round(a, 4), round(b, 4), round(h, 4)],
                z=z,
                material=material,
                bump=bump,
            )
        )

    def sign(self, name, draw, *args, **kw):
        """Makes a picture once and gives its material name."""
        self.pictures[name] = (draw, args, kw)
        return "sign_" + name

    @staticmethod
    def turned(x, y, yaw):
        c, s = math.cos(yaw), math.sin(yaw)
        return lambda u, v: (x + u * c - v * s, y + u * s + v * c)

    # ---- products ----
    def carton(self, g, x, y, z, size, yaw=0.0, look=0):
        """A closed cardboard box with tape along its long side."""
        a, b, h = size[:3]
        at = self.turned(x, y, yaw)
        g.box(x, y, z, a, b, h, f"card{look % 3}", yaw, 0.005, 0.62)
        if a >= b:
            g.box(x, y, z + h - 0.0004, a * 0.985, 0.05, 0.0012, "tape", yaw)
        else:
            g.box(x, y, z + h - 0.0004, 0.05, b * 0.985, 0.0012, "tape", yaw)
        for q in (-1, 1):
            if a >= b:
                g.box(*at(q * a / 2, 0), z + h - 0.06, 0.0012, 0.05, 0.055, "tape", yaw)
            else:
                g.box(*at(0, q * b / 2), z + h - 0.06, 0.05, 0.0012, 0.055, "tape", yaw)

    def tote(self, g, x, y, z, yaw=0.0, color="tote_blue", size=CRATE):
        a, b, h = size[:3]
        at = self.turned(x, y, yaw)
        g.box(x, y, z, a - 0.03, b - 0.03, 0.006, color, yaw)
        for q in (-1, 1):
            g.box(*at(0, q * (b / 2 - 0.012)), z, a - 0.02, 0.004, h, color, yaw)
            g.box(*at(q * (a / 2 - 0.012), 0), z, 0.004, b - 0.02, h, color, yaw)
            for zz in (h - 0.02, h - 0.075):
                g.box(*at(0, q * (b / 2 - 0.004)), z + zz, a, 0.012, 0.012, color, yaw, 0.002)
                g.box(*at(q * (a / 2 - 0.004), 0), z + zz, 0.012, b, 0.012, color, yaw, 0.002)
            for i in range(5):
                g.box(
                    *at(-a / 2 + 0.02 + i * (a - 0.04) / 4, q * (b / 2 - 0.005)),
                    z + 0.004,
                    0.006,
                    0.012,
                    h - 0.02,
                    color,
                    yaw,
                )
            for i in range(4):
                g.box(
                    *at(q * (a / 2 - 0.005), -b / 2 + 0.02 + i * (b - 0.04) / 3),
                    z + 0.004,
                    0.012,
                    0.006,
                    h - 0.02,
                    color,
                    yaw,
                )

    def pallet(self, x, y, yaw=0.0):
        g, at = self.main, self.turned(x, y, yaw)
        for v in (-0.35, 0, 0.35):
            g.box(*at(0, v), 0, 1.2, 0.1, 0.022, "wood", yaw, 0.003)
            for u in (-0.52, 0, 0.52):
                g.box(*at(u, v), 0.022, 0.145, 0.1, 0.078, "wood", yaw, 0.003)
        for u in (-0.52, 0, 0.52):
            g.box(*at(u, 0), 0.1, 0.145, 0.8, 0.022, "wood", yaw, 0.003)
        for v, w in ((-0.3275, 0.145), (-0.163, 0.1), (0, 0.145), (0.163, 0.1), (0.3275, 0.145)):
            g.box(*at(0, v), 0.122, 1.2, w, 0.022, "wood", yaw, 0.003)

    def new_box(self, size, group, x, y, z, yaw=0.0, place="shelf", shelf=0):
        """Registers a product and gives its number. (x, y, z) is the middle of its bottom."""
        n = len(self.boxes) + 1
        box = dict(
            tag=n if n <= TAGS else 0, id=f"BOX-{n:03d}", size=size, group=group, place=place, shelf=shelf
        )
        self.boxes.append(box | dict(at=[round(v, 4) for v in (x, y, z, yaw)], faces=[]))
        return self.boxes[-1]

    # ---- storage ----
    def rack(self, index, x, y0, block):
        g, n, d = self.main, self.s["bays"], RACK_DEPTH
        for k in range(n + 1):
            y = y0 + k * BAY
            for q in (-1, 1):
                px = x + q * (d / 2 - 0.025)
                g.box(px, y, 0.006, 0.05, 0.055, RACK_HEIGHT, "post", 0, 0.003, 0.25)
                g.box(px, y, 0, 0.10, 0.10, 0.006, "steel")
            heights = [0.18, 0.55, 0.92, 1.29]
            for i, (a, b) in enumerate(zip(heights, heights[1:])):
                e = 1 if i % 2 else -1
                g.bar((x - e * (d / 2 - 0.05), y, a), (x + e * (d / 2 - 0.05), y, b), 0.025, 0.02, "navy")
            for z in (0.18, 1.29):
                g.bar((x - d / 2 + 0.05, y, z), (x + d / 2 - 0.05, y, z), 0.025, 0.02, "navy")
        for k in range(n):
            middle = y0 + (k + 0.5) * BAY
            for level, z in enumerate(LEVELS):
                for q in (-1, 1):
                    g.box(
                        x + q * (d / 2 - 0.02),
                        middle,
                        z - 0.055,
                        0.04,
                        BAY - 0.056,
                        0.075,
                        "orange",
                        0,
                        0.003,
                    )
                    for e in (-1, 1):
                        g.box(
                            x + q * (d / 2 - 0.012),
                            middle + e * (BAY / 2 - 0.055),
                            z - 0.075,
                            0.012,
                            0.05,
                            0.13,
                            "orange",
                            0,
                            0.002,
                        )
                g.box(x, middle, z + 0.018, d - 0.03, BAY - 0.06, 0.008, "deck")
                self.shelf(index, x, y0, block, k, level, z + 0.026)
        length = n * BAY
        for e in (-1, 1):
            y = y0 + length / 2 + e * (length / 2 + 0.16)
            g.box(x, y, 0, d + 0.10, 0.06, 0.32, "yellow", 0, 0.01)
            g.sign(x, y + e * 0.0308, 0.16, d + 0.06, 0.25, "hazard", (0, e, 0), uv=(0, 0, 2, 0.9))
            self.solid(f"guard_{block}{index}{'ab'[e > 0]}", x, y, d + 0.10, 0.06, 0.32)
        self.rack_body(f"rack_{block}{index}", x, y0, [self.is_real(index, block, k) for k in range(n)])

    def stops_of(self, index, block, bay):
        """The stops from which this part of a rack can be reached: rack i is left of aisle i and right of aisle i - 1."""
        aisles = list(self.layout.aisle_x)
        return [
            f"{aisles[j]}{block * self.s['bays'] + bay + 1}"
            for j in (index, index - 1)
            if 0 <= j < len(aisles)
        ]

    def is_real(self, index, block, bay):
        """Are the boxes here separate things that a robot can take out? (movable_stops in the settings)"""
        return any(stop in self.s["movable_stops"] for stop in self.stops_of(index, block, bay))

    def rack_body(self, name, x, y0, real):
        """What the physics knows of a rack. Closed bays are one simple block, which is fast. Bays with movable boxes have real
        shelves and posts, so an arm can reach in."""
        k, n, d = 0, len(real), RACK_DEPTH
        while k < n:
            j = k
            while j < n and real[j] == real[k]:
                j += 1
            if not real[k]:
                self.solid(
                    f"{name}_{k}", x, y0 + (k + j) / 2 * BAY, d + 0.02, (j - k) * BAY + 0.07, RACK_HEIGHT
                )
            else:
                for bay in range(k, j):
                    for level, z in enumerate(LEVELS):
                        self.solid(
                            f"{name}_{bay}_shelf{level}",
                            x,
                            y0 + (bay + 0.5) * BAY,
                            d,
                            BAY - 0.056,
                            0.081,
                            z=z - 0.055,
                            bump=False,
                        )
                for post in range(k, j + 1):
                    for q in (-1, 1):
                        self.solid(
                            f"{name}_{post}_post{'ab'[q > 0]}",
                            x + q * (d / 2 - 0.025),
                            y0 + post * BAY,
                            0.05,
                            0.055,
                            RACK_HEIGHT,
                        )
            k = j

    def plan(self, index, bay, level):
        """What stands on one shelf, from one end to the other. Heavy boxes are always low, as in a real warehouse."""
        r = self.rng
        if self.s["arrangement"] == "randomized":
            return [r.choice(["S", "S", "M", "M", "L", "crate"]) for _ in range(8)]
        return [
            (["L", "L"], ["L", "M", "S"], ["M", "M", "M", "M"]),
            (["M", "M", "M", "M"], ["crate"] * 4, ["M", "M", "S", "S", "S"]),
            (["S"] * 6, ["M", "M", "S", "S", "S"], ["S", "S", "crate", "crate", "S"]),
        ][level][(index + 2 * bay + self.s["seed"]) % 3]

    def shelf(self, index, x, y0, block, bay, level, z):
        """Fills one shelf. Group A (needed often) is near the road, group C is far away."""
        r, tidy = self.rng, self.s["arrangement"] != "randomized"
        rank = (block * self.s["bays"] + bay) / max(1, self.s["blocks"] * self.s["bays"] - 1)
        near = GROUPS[min(2, int(rank * 2.999))]
        room, real = BAY - 0.075, self.is_real(index, block, bay)
        things, used = [], 0.0
        for kind in self.plan(index, bay, level):
            length, width = CRATE[:2] if kind == "crate" else SIZES[kind][:2]
            along, deep = (width, length) if length <= RACK_DEPTH - 0.03 else (length, width)
            turn = 0.0 if kind == "crate" else r.uniform(-0.008, 0.008) if tidy else r.uniform(-0.05, 0.05)
            needs = along * math.cos(turn) + deep * abs(math.sin(turn))
            if used + needs + 0.012 * (len(things) + 2) > room:
                continue
            things.append((kind, needs, along, deep, turn))
            used += needs
        gap = (room - used) / (len(things) + 1)
        u = y0 + bay * BAY + 0.0375
        for kind, needs, along, deep, turn in things:
            space = gap if tidy else gap * r.uniform(0.35, 1.0)
            y, u = u + space + needs / 2, u + space + needs
            if r.random() < 0.08:  # an empty place now and then looks real
                continue
            if kind == "crate":
                self.tote(
                    self.main,
                    x,
                    y,
                    z,
                    math.pi / 2 if deep > along else 0.0,
                    r.choice(["tote_blue", "tote_grey", "tote_grey"]),
                )
                continue
            group = near if tidy else r.choice(GROUPS)
            yaw = turn if deep >= along else math.pi / 2 + turn
            box = self.new_box(kind, group, x, y, z, yaw, "shelf", level + 1)
            height = SIZES[kind][2]
            if real:
                self.add_moving_box(box)
            else:
                self.carton(self.main, x, y, z, SIZES[kind], yaw, r.randint(0, 2))
            for q in (-1, 1):
                stop = next(
                    (n for n in self.stops_of(index, block, bay) if (self.layout.stops[n][0] > x) == (q > 0)),
                    None,
                )
                if stop is None:
                    continue
                out, c, s = q * (deep / 2 + 0.003), math.cos(turn), math.sin(turn)
                fx, fy, fz = x + out * c, y + out * s, z + height * 0.52
                if not real and box["tag"]:
                    self.main.sign(fx, fy, fz, *LABEL, f"label{box['tag']}", (q * c, q * s, 0))
                box["faces"].append(
                    dict(
                        aisle=stop[0],
                        stop=stop,
                        side="left" if q > 0 else "right",
                        x=round(fx, 4),
                        y=round(fy, 4),
                        z=round(fz, 4),
                        normal=[q, 0],
                    )
                )

    def hide_labels(self):
        """Real life: some boxes have no label (missing_labels), and tape covers a part of some others (dirty_labels)."""
        shown = [b for b in self.boxes if b["tag"] and b["place"] == "shelf"]
        self.rng.shuffle(shown)
        missing, dirty = self.s["missing_labels"], self.s["dirty_labels"]
        for b in shown[:missing]:
            self.main.parts.pop(f"label{b['tag']}", None)
            b["tag"] = 0
        for b in shown[missing : missing + dirty]:
            b["dirty"] = True

    def storage(self):
        lay, g = self.layout, self.main
        for b, y0 in enumerate(lay.block_y):
            for i, x in enumerate(lay.rack_x):
                self.rack(i, x, y0, b)
        for a, x in lay.aisle_x.items():
            letter = self.sign("aisle_" + a, signs.floor_letter, a)
            for y0 in lay.block_y:
                for q in (-1, 1):
                    g.strip(
                        [(x + q * 0.66, y0 - 0.12), (x + q * 0.66, y0 + lay.block_length + 0.12)],
                        0.05,
                        "paint_yellow",
                        0.0010,
                    )
            g.sign(x + 0.42, FIRST_SIGN_Y, 0.0012, 0.40, 0.40, letter, up=(0, 1, 0))
            # the same letter above the aisle, to see it from far away
            self.hanging(f"aisle_{a}", letter, x, lay.block_y[0] - 0.05, 0.42, 0.42, 1.95)
            self.lit.append(letter)

    # ---- signs ----
    def hanging(self, name, material, x, y, w, h, z, facing=-1):
        g = self.main
        g.box(x, y, z, w + 0.05, 0.035, h + 0.05, "sign_back", 0, 0.006)
        for e in (-1, 1):
            g.sign(x, y + e * 0.0185, z + h / 2 + 0.025, w, h, material, (0, e, 0))
            self.decor.box(x + e * w * 0.40, y, z + h + 0.05, 0.008, 0.008, WALL - z - h - 0.05, "grey")

    def zone_signs(self):
        lay = self.layout
        for z in lay.zones:
            name = z["id"].lower()
            m = self.sign(name, signs.zone_sign, z["id"], z["name"], ZONE_COLORS[z["kind"]])
            x, y, (w, h) = z["x"], z["y"], z["size"]
            if z["kind"] in ("receiving", "packing", "shipping"):
                self.hanging(name, m, x, ROAD_HALF + 0.55, 2.2, 0.55, 2.35)
                self.main.sign(x, lay.y1 - 0.03, 3.05, 2.6, 0.65, m, (0, -1, 0))
            elif z["kind"] in ("testing", "maintenance", "parking"):
                size, middle, line = min(2.4, w * 0.8), x, z["goal"][0]
                if (
                    abs(x - line) < size / 2 + 0.1
                ):  # the blue line would cross the sign: put it beside the line
                    size = min(size, x + w / 2 - line - 0.16)
                    middle = line + 0.16 + size / 2
                self.main.sign(middle, -(ROAD_HALF + 0.20), 0.0012, size, size / 4, m, up=(0, 1, 0))
                self.main.sign(x, lay.y0 + 0.03, 2.7, min(2.6, w), min(2.6, w) / 4, m, (0, 1, 0))
            elif z["kind"] == "inspection":
                self.main.sign(12.9, y + h / 2 + 0.012, DECK["height"] / 2, 1.2, 0.30, m, (0, 1, 0))
            elif z["kind"] == "charging":
                self.main.sign(0.0, -0.78, 0.0012, 1.1, 0.275, m, up=(0, 1, 0))
            elif z["kind"] == "storage":  # at the end of the aisles, where the robot can see it too
                self.main.sign(z["goal"][0], lay.y1 - 0.03, 0.95, 1.4, 0.35, m, (0, -1, 0))

    def floor_marks(self):
        lay, g = self.layout, self.main
        yellow, white, z = "paint_yellow", "paint_white", 0.0010
        gaps = sorted(
            (x - 0.62, x + 0.62)
            for x in [self.layout.zone(k)["goal"][0] for k in ("receiving", "packing", "shipping")]
            + list(lay.aisle_x.values())
        )
        self.edge(lay.x0 + 0.6, lay.x1 - 0.5, ROAD_HALF, gaps, yellow, z)
        gaps = sorted(
            (x - 0.62, x + 0.62)
            for x in [lay.zone(k)["goal"][0] for k in ("testing", "parking", "maintenance")]
            + ([DECK["ramp_x"]] if self.s["deck"] else [])
        )
        self.edge(lay.x0 + 0.6, lay.x1 - 0.5, -ROAD_HALF, gaps, yellow, z)
        for y in (lay.back_road, lay.cross_road):
            if y:
                for q in (-1, 1):
                    if y == lay.back_road and q > 0:
                        g.strip([(lay.rack_x[0], y + 0.62), (lay.rack_x[-1], y + 0.62)], 0.05, yellow, z)
        for zone in lay.zones:
            if zone["kind"] in ("receiving", "packing", "shipping", "maintenance", "testing", "parking"):
                x, y, (w, h) = zone["x"], zone["y"], zone["size"]
                corners = [
                    (x - w / 2, y - h / 2),
                    (x + w / 2, y - h / 2),
                    (x + w / 2, y + h / 2),
                    (x - w / 2, y + h / 2),
                ]
                for i, (cx, cy) in enumerate(corners):  # corner marks, as in 5S: calm, but clear
                    sx, sy = (1 if i in (0, 3) else -1), (1 if i in (0, 1) else -1)
                    g.strip([(cx + sx * 0.45, cy), (cx, cy)], 0.06, white, z)
                    g.strip([(cx, cy), (cx, cy + sy * 0.45)], 0.06, white, z + 0.0002)
        # direction arrows on the road: this is how the material flows
        for i in range(int((lay.x1 - lay.x0 - 4) // 3.6)):
            x, y = lay.x0 + 3.3 + i * 3.6, 0.48
            g.face("paint_white", [(x + 0.24, y, z), (x + 0.02, y + 0.13, z), (x + 0.02, y - 0.13, z)])
            g.strip([(x - 0.24, y), (x + 0.02, y)], 0.08, "paint_white", z)
        d = 0.42
        g.strip([(-d, -d), (d, -d), (d, d), (-d, d)], 0.045, "paint_green", z, True)
        p = lay.zone("parking")
        for i, x in enumerate((p["x"] - 0.55, p["x"] + 0.55)):
            g.strip(
                [
                    (x - 0.36, p["y"] - 0.40),
                    (x + 0.36, p["y"] - 0.40),
                    (x + 0.36, p["y"] + 0.40),
                    (x - 0.36, p["y"] + 0.40),
                ],
                0.045,
                "paint_white",
                z,
                True,
            )
            g.sign(
                x,
                p["y"] - 0.56,
                0.0012,
                0.26,
                0.20,
                self.sign(f"p{i + 1}", signs.floor_letter, f"P{i + 1}", signs.SOFT_WHITE, size=(260, 200)),
                up=(0, 1, 0),
            )
        w, h = SORT_FIELD
        for group, (x, y) in lay.sort_fields.items():
            corners = [
                (x - w / 2, y - h / 2),
                (x + w / 2, y - h / 2),
                (x + w / 2, y + h / 2),
                (x - w / 2, y + h / 2),
            ]
            g.strip(corners, 0.045, "paint_white", z, True)
            plate = self.sign(
                "sort_" + group, signs.floor_letter, group, signs.STICKERS[group], signs.SOFT_WHITE
            )
            g.sign(x, y, 0.0012, 0.36, 0.36, plate, up=(0, 1, 0))
        self.guide_line()

    def edge(self, x0, x1, y, gaps, material, z):
        """A road edge with an opening at every place where the robot turns off."""
        x = x0
        for a, b in gaps:
            if a > x:
                self.main.strip([(x, y), (a, y)], 0.06, material, z)
            x = max(x, b)
        self.main.strip([(x, y), (x1, y)], 0.06, material, z)

    def guide_line(self):
        g, full = self.main, self.s["line"] == "full"
        for i, line in enumerate(self.layout.lines):
            z, P = 0.0016 + 0.0002 * i, line["points"]
            if full:
                g.strip(P, LINE_WIDTH, "line", z)
                continue
            dense = []
            for a, b in zip(P, P[1:]):
                n = max(1, int(math.dist(a, b) / 0.05))
                dense += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
            dense.append(P[-1])
            k = 0
            while k < len(dense) - 1:  # a worn line: pieces with gaps
                j = min(len(dense) - 1, k + self.rng.randint(8, 28))
                g.strip(dense[k : j + 1], LINE_WIDTH, "line", z)
                k = j + self.rng.randint(4, 14)
        for x, y in self.layout.stops.values():
            g.strip([(x - 0.11, y), (x + 0.11, y)], LINE_WIDTH, "line", 0.0013)

    # ---- stations ----
    def charger(self):
        g = self.main
        g.box(-0.62, 0, 0, 0.16, 0.44, 0.66, "black", 0, 0.012)
        g.box(-0.59, 0, 0.66, 0.10, 0.32, 0.02, "grey", 0, 0.006)
        g.box(-0.5385, 0, 0.20, 0.003, 0.24, 0.03, "light_green")
        g.box(-0.53, 0, 0, 0.08, 0.24, 0.045, "grey", 0, 0.006)
        g.sign(-0.5385, 0, 0.45, 0.24, 0.16, "label0", (1, 0, 0))
        self.solid("charger", -0.62, 0, 0.16, 0.44, 0.68, "plastic")

    def door(self, x, facing=-1):
        """A roller door in the back wall, with dock bumpers."""
        g, y = self.main, self.layout.y1
        for i in range(22):
            g.box(x, y - 0.03, 0.02 + i * 0.115, 2.1, 0.03, 0.105, "door", 0, 0.012)
        for q in (-1, 1):
            g.box(x + q * 1.11, y - 0.05, 0, 0.12, 0.10, 2.6, "yellow", 0, 0.006)
        self.decor.box(x, y - 0.09, 2.55, 2.4, 0.18, 0.12, "grey", 0, 0.01)
        if self.night:  # emergency exit: a green sign with its own light
            m = self.sign("exit", signs.exit_sign)
            g.box(x, y - 0.13, 2.68, 0.56, 0.05, 0.26, "sign_back", 0, 0.006)
            g.sign(x, y - 0.157, 2.81, 0.52, 0.22, m, (0, -1, 0))
            self.lit.append(m)
        self.decor.box(x + 1.28, y - 0.05, 1.45, 0.09, 0.05, 0.26, "grey", 0, 0.006)
        self.decor.box(x + 1.28, y - 0.078, 1.60, 0.05, 0.006, 0.05, "light_green")

    def loaded_pallet(self, name, x, y, yaw, *layers):
        """A Euro pallet with full layers, as packed in real life. layers: (kind, how many), from bottom to top."""
        self.pallet(x, y, yaw)
        at, z = self.turned(x, y, yaw), 0.144
        for k, (kind, count) in enumerate(layers):
            if kind == "L":
                spots, turn = [(u, v) for u in (-0.3, 0.3) for v in (-0.2, 0.2)], 0.0
            else:  # M boxes and crates: 8 in one layer
                spots, turn = [(u, v) for u in (-0.45, -0.15, 0.15, 0.45) for v in (-0.2, 0.2)], math.pi / 2
            height = CRATE[2] if kind == "crate" else SIZES[kind][2]
            for i, (u, v) in enumerate(spots[:count]):
                if kind == "crate":
                    self.tote(
                        self.main, *at(u, v), z, yaw + turn, "tote_grey" if (i + k) % 3 else "tote_blue"
                    )
                else:
                    self.carton(
                        self.main,
                        *at(u, v),
                        z,
                        SIZES[kind],
                        yaw + turn + self.rng.uniform(-0.008, 0.008),
                        i + k,
                    )
            z += height + 0.002
        self.solid(name, x, y, 1.21, 0.82, z, "plastic" if layers[0][0] == "crate" else "cardboard", yaw)

    def receiving(self):
        z = self.layout.zone("receiving")
        x, top = z["x"], z["y"] + z["size"][1] / 2
        self.door(x)
        self.loaded_pallet("pallet_in_1", x - 0.92, top - 0.75, math.pi / 2, ("L", 4), ("M", 5))
        self.loaded_pallet("pallet_in_2", x + 0.92, top - 0.75, math.pi / 2, ("crate", 8), ("crate", 3))
        # this pallet carries boxes that really move
        px, py = x + 0.98, top - 2.55
        self.pallet(px, py, math.pi / 2)
        self.solid("pallet_in_3", px, py, 1.2, 0.8, 0.144, "wood", math.pi / 2, bump=False)
        spots = [
            ("M", -0.18, 0.02),
            ("L", -0.08, -0.38),
            ("S", -0.23, 0.31),
            ("S", 0.22, 0.02),
            ("M", 0.14, 0.42),
            ("S", -0.24, 0.52),
        ]
        for i, (size, u, v) in enumerate(spots[: self.s["movable_boxes"]]):
            self.product(size, GROUPS[i % 3], px + u, py + v, 0.146)
        self.table(x - 1.0, top - 2.55, 0.75, 1.3, "table_in", scale=True)

    def product(self, size, group, x, y, z=0.0, yaw=0.0, place="floor"):
        """A labelled box that really moves."""
        return self.add_moving_box(self.new_box(size, group, x, y, z, yaw, place))

    def add_moving_box(self, box):
        """Its own Gazebo model with mass and friction: for pushing, sorting and gripping."""
        x, y, z, yaw = box["at"]
        length, width, height, mass = SIZES[box["size"]]
        self.moving.append(
            dict(
                name=box["id"].lower().replace("-", "_"),
                look="box",
                size=box["size"],
                tag=box["tag"],
                x=x,
                y=y,
                z=z,
                yaw=yaw,
                shape=["box", length, width, height],
                mass=mass,
                grip=FRICTION,
                material="cardboard",
                rolls=False,
            )
        )
        return self.moving[-1]

    def table(self, x, y, a, b, name, scale=False):
        g, h = self.main, 0.78
        g.box(x, y, h - 0.04, a, b, 0.04, "table", 0, 0.004)
        for u in (-1, 1):
            for v in (-1, 1):
                g.box(x + u * (a / 2 - 0.05), y + v * (b / 2 - 0.05), 0, 0.05, 0.05, h - 0.04, "steel_blue")
        g.box(x, y, 0.16, a - 0.10, b - 0.10, 0.02, "steel_blue")
        self.decor.box(x - a * 0.18, y + b * 0.28, h, 0.05, 0.24, 0.02, "grey", 0, 0.004)
        self.decor.box(x - a * 0.18, y + b * 0.28, h + 0.02, 0.02, 0.04, 0.12, "grey")
        self.decor.box(x - a * 0.18, y + b * 0.28, h + 0.12, 0.03, 0.40, 0.25, "black", 0, 0.006)
        self.decor.box(x - a * 0.18 + 0.0165, y + b * 0.28, h + 0.14, 0.002, 0.37, 0.21, "screen_glow")
        if scale:
            self.decor.box(x, y - b * 0.22, h, 0.40, 0.36, 0.05, "steel", 0, 0.006)
            self.carton(self.decor, x, y - b * 0.22, h + 0.05, SIZES["S"], 0.12, 1)
        self.solid(name, x, y, a, b, h, "steel")

    def packing(self):
        z = self.layout.zone("packing")
        x, top, g = z["x"], z["y"] + z["size"][1] / 2, self.main
        self.table(x - 0.85, top - 1.35, 0.75, 1.9, "packing_table")
        self.carton(self.decor, x - 0.80, top - 1.75, 0.78, SIZES["S"], 0.1, 0)
        self.decor.box(x - 0.95, top - 2.05, 0.78, 0.26, 0.10, 0.12, "orange", 0, 0.01)
        # roller conveyor from packing to shipping
        x0, x1, y = x - 0.25, self.layout.zone("shipping")["x"] - 0.55, top - 1.0
        for e in (-1, 1):
            g.box((x0 + x1) / 2, y + e * 0.27, 0.62, x1 - x0, 0.04, 0.10, "steel_blue", 0, 0.004)
        n = int((x1 - x0) / 0.11)
        for i in range(n):
            rx = x0 + 0.05 + i * (x1 - x0 - 0.1) / (n - 1)
            self.decor.bar((rx, y - 0.25, 0.69), (rx, y + 0.25, 0.69), 0.045, 0.045, "steel")
        for i in range(4):
            lx = x0 + 0.12 + i * (x1 - x0 - 0.24) / 3
            for e in (-1, 1):
                g.box(lx, y + e * 0.27, 0, 0.05, 0.05, 0.62, "steel_blue")
        self.solid("conveyor", (x0 + x1) / 2, y, x1 - x0, 0.58, 0.72)
        for i, size in enumerate(("M", "S", "L")):
            self.carton(self.main, x0 + 0.45 + i * 0.80, y, 0.713, SIZES[size], 0.03 * i, i)

    def shipping(self):
        z = self.layout.zone("shipping")
        x, top = z["x"], z["y"] + z["size"][1] / 2
        self.door(x)
        self.loaded_pallet("pallet_out_1", x + 0.70, top - 0.80, math.pi / 2, ("L", 4), ("L", 4))
        self.loaded_pallet("pallet_out_2", x + 0.70, top - 2.35, math.pi / 2, ("M", 8), ("M", 6))

    def maintenance(self):
        z, g = self.layout.zone("maintenance"), self.main
        x, y = z["x"] + 0.55, z["y"] - z["size"][1] / 2 + 0.40
        self.table(x, y, 1.9, 0.7, "workbench")
        # tool board with a place for every tool (5S)
        g.box(x, y - 0.32, 0.95, 1.7, 0.03, 0.85, "steel_blue", 0, 0.006)
        for i in range(9):
            self.decor.box(
                x - 0.70 + i * 0.175,
                y - 0.298,
                1.12 + 0.10 * (i % 3),
                0.035,
                0.018,
                0.34 - 0.06 * (i % 4),
                ("orange", "grey", "steel")[i % 3],
                0,
                0.004,
            )
        self.decor.round(
            x - 1.25,
            y + 0.1,
            0,
            [(0.075, 0), (0.08, 0.02), (0.08, 0.40), (0.03, 0.47), (0.03, 0.52)],
            "red",
            20,
        )
        self.solid("extinguisher", x - 1.25, y + 0.1, 0.16, 0.16, 0.5, "steel")

    def testing(self):
        """Room for your own ideas, with a few things to push. Three painted fields to sort boxes by their group.
        The floor has a steel plate and some water: listen to the wheels."""
        z, g = self.layout.zone("testing"), self.main
        x, y = z["x"], z["y"]
        px, py = x + 0.45, y + 1.20
        g.box(px, py, 0, 0.9, 0.9, 0.0015, "plate", 0, 0, 0.5)
        self.ground.append(dict(kind="steel", x=px, y=py, size=[0.9, 0.9]))
        wx, wy, ring = x + 2.05, y - 1.25, []
        for i in range(40):
            t = 2 * math.pi * i / 40
            r = 0.50 * (1 + 0.16 * math.sin(2 * t + 1) + 0.09 * math.sin(3 * t) + 0.05 * math.sin(5 * t + 2))
            ring.append((wx + r * math.cos(t), wy + 0.92 * r * math.sin(t), 0.0012))
        g.face("water", ring)
        self.ground.append(dict(kind="water", x=wx, y=wy, size=[0.92, 0.85]))
        # every box starts in front of the wrong field
        fields = self.layout.sort_fields
        for (group, size), at in zip((("B", "M"), ("C", "S"), ("A", "M")), fields.values()):
            self.product(size, group, at[0], y - 0.05, 0.0, math.pi / 2, "sort")

        def loose(name, look, u, v, **k):
            self.moving.append(
                dict(name=name, look=look, x=round(x + u, 4), y=round(y + v, 4), z=0.0, yaw=0.0, rolls=False)
                | k
            )

        ball = dict(mass=0.42, material="rubber", shape=["round", 0.11, 0.22], grip=0.8, rolls=True)
        drum = dict(mass=1.6, material="steel", shape=["round", 0.14, 0.36], grip=0.28)
        loose("ball", "ball", 1.75, 0.95, **ball)
        loose(
            "crate",
            "tote",
            1.45,
            0.05,
            mass=CRATE[3],
            material="plastic",
            shape=["box", *CRATE[:3]],
            grip=0.30,
        )
        loose("drum_1", "drum", 2.25, 0.10, **drum)
        loose("drum_2", "drum", 2.56, 0.10, **drum)

    def deck(self):
        """A raised floor with a ramp: about 10 degrees, which the robot can climb."""
        g, z, h = self.main, self.layout.zone("inspection"), DECK["height"]
        x, y, (w, d) = z["x"], z["y"], z["size"]
        rx, ry, rl, rw = DECK["ramp_x"], DECK["ramp_y"], DECK["ramp_length"], DECK["ramp_width"] / 2
        edge = ry - rl
        g.box(x, y, h - 0.02, w, d, 0.02, "plate", 0, 0, 0.5)
        g.box(x, y, 0.0, w - 0.04, d - 0.04, h - 0.02, "steel_blue")
        a, b, c, e = (rx - rw, ry, 0.0), (rx + rw, ry, 0.0), (rx + rw, edge, h), (rx - rw, edge, h)
        g.face("ramp", [a, e, c, b], [(0, 0), (0, rl / 0.5), (2 * rw / 0.5, rl / 0.5), (2 * rw / 0.5, 0)])
        g.face("steel_blue", [b, c, (rx + rw, edge, 0)])
        g.face("steel_blue", [a, (rx - rw, edge, 0), e])
        for q in (-1, 1):
            g.face(
                "paint_yellow",
                [
                    (rx + q * (rw - 0.03) - 0.03, ry, 0.002),
                    (rx + q * (rw - 0.03) - 0.03, edge, h + 0.002),
                    (rx + q * (rw - 0.03) + 0.03, edge, h + 0.002),
                    (rx + q * (rw - 0.03) + 0.03, ry, 0.002),
                ],
            )
        lw = LINE_WIDTH / 2
        g.face(
            "line",
            [
                (rx - lw, ry, 0.003),
                (rx - lw, edge, h + 0.003),
                (rx + lw, edge, h + 0.003),
                (rx + lw, ry, 0.003),
            ],
        )
        g.strip(
            [(rx, edge), (rx, y + 0.3), (rx + 0.09, y + 0.09), (rx + 0.3, y), (z["goal"][0] + 0.25, y)],
            LINE_WIDTH,
            "line",
            h + 0.003,
        )
        # a rail around it. The lower bar is at the height of the lidar, so robots can see the edge
        x0, x1, y0, y1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2
        sides = [
            ((x0, y1), (rx - rw - 0.03, y1)),
            ((rx + rw + 0.03, y1), (x1, y1)),
            ((x1, y1), (x1, y0)),
            ((x1, y0), (x0, y0)),
            ((x0, y0), (x0, y1)),
        ]
        for k, (p, q) in enumerate(sides):
            n = max(1, round(math.dist(p, q) / 1.1))
            for i in range(n + 1):
                g.box(
                    p[0] + (q[0] - p[0]) * i / n,
                    p[1] + (q[1] - p[1]) * i / n,
                    h,
                    0.035,
                    0.035,
                    0.46,
                    "steel",
                    0,
                )
            for zz in (0.166, 0.45):
                g.bar((*p, h + zz), (*q, h + zz), 0.035, 0.035, "yellow")
            self.solid(
                f"deck_rail_{k}",
                (p[0] + q[0]) / 2,
                (p[1] + q[1]) / 2,
                abs(q[0] - p[0]) + 0.04,
                abs(q[1] - p[1]) + 0.04,
                0.47,
                z=h,
            )
        self.solid("deck", x, y, w, d, h, "steel", bump=False)
        self.slope = dict(x=rx, y=(ry + edge) / 2, length=rl, width=2 * rw, height=h)

    def barriers(self):
        """Closed aisles. The lower board is at the height of the lidar."""
        lay, g = self.layout, self.main
        m = self.sign("closed", signs.floor_letter, "CLOSED", (172, 58, 48), signs.SOFT_WHITE, (512, 200))
        for a in self.s["closed_aisles"]:
            if a not in lay.aisle_x:
                raise ValueError(f"closed_aisles: there is no aisle {a}")
            x, y = lay.aisle_x[a], lay.block_y[0] + 0.35
            for q in (-0.55, 0.55):
                g.box(x + q, y, 0, 0.05, 0.36, 0.03, "black", 0, 0.004)
                g.box(x + q, y, 0.03, 0.035, 0.035, 0.95, "white", 0, 0.003)
            for z in (0.09, 0.62):
                g.box(x, y, z, 1.26, 0.02, 0.20, "white", 0, 0.002)
                g.sign(x, y - 0.0105, z + 0.10, 1.25, 0.19, "barrier", (0, -1, 0), uv=(0, 0, 3.2, 0.5))
            g.sign(x, y - 0.012, 0.93, 0.50, 0.195, m, (0, -1, 0))
            g.box(x, y, 0.83, 0.52, 0.02, 0.20, "white", 0, 0.002)
            self.solid(f"barrier_{a}", x, y, 1.26, 0.06, 1.0, "wood")

    # ---- the building ----
    def building(self):
        lay, g, dec = self.layout, self.main, self.decor
        x0, x1, y0, y1 = lay.x0, lay.x1, lay.y0, lay.y1
        w, d, cx, cy = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
        g.face(
            "floor", [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)]
        )
        # walls and ceiling can only be seen from the inside, so you can look in from outside
        for name, x, y, length, n in (
            ("north", cx, y1, w, (0, -1, 0)),
            ("south", cx, y0, w, (0, 1, 0)),
            ("west", x0, cy, d, (1, 0, 0)),
            ("east", x1, cy, d, (-1, 0, 0)),
        ):
            g.sign(x, y, WALL / 2, length, WALL, "wall_" + name, n)
        g.sign(cx, cy, WALL, w, d, "ceiling", (0, 0, -1), up=(0, 1, 0))
        self.lamps = []
        nx, ny = max(3, round(w / 3.0)), max(3, round(d / 3.6))
        for i in range(nx):  # rows of lamps along the hall
            for j in range(ny):
                x, y = x0 + w * (i + 0.5) / nx, y0 + d * (j + 0.5) / ny
                # night shift: every second lamp above the main road, and only a few others
                on = not self.night or (i % 2 == 0 if abs(y) < d / ny / 2 else (i + 2 * j) % 5 == 0)
                g.sign(
                    x,
                    y,
                    WALL - 0.05,
                    w / nx * 0.86,
                    0.17,
                    "lamp" if on else "lamp_off",
                    (0, 0, -1),
                    up=(0, 1, 0),
                )
                if on:
                    self.lamps.append((x, y))
        for name, x, y, a, b in (
            ("north", cx, y1 + 0.1, w + 0.4, 0.2),
            ("south", cx, y0 - 0.1, w + 0.4, 0.2),
            ("west", x0 - 0.1, cy, 0.2, d + 0.4),
            ("east", x1 + 0.1, cy, 0.2, d + 0.4),
        ):
            self.solid("wall_" + name, x, y, a, b, WALL, "concrete")
        # steel columns on the back wall, only where they hide nothing
        z = lay.zone
        spots = [
            x0 + 0.25,
            (z("receiving")["x"] + 1.4 + lay.rack_x[0]) / 2 + 0.1,
            lay.rack_x[-1] + 0.62,
            (z("packing")["x"] + z("shipping")["x"]) / 2,
            x1 - 0.35,
        ]
        for n, x in enumerate(spots):
            g.box(x, y1 - 0.08, 0, 0.15, 0.15, WALL, "steel_blue", 0, 0.006)
            dec.box(x, y1 - 0.085, 0, 0.19, 0.19, 0.95, "yellow", 0, 0.01)
            self.solid(f"column_{n}", x, y1 - 0.085, 0.19, 0.19, WALL)
        for x, e in ((x0, 1), (x1, -1)):  # low guard rail along the short walls
            g.box(x + e * 0.06, cy, 0.14, 0.05, d - 0.5, 0.14, "yellow", 0, 0.008)
            for i in range(int(d // 1.8)):
                g.box(
                    x + e * 0.06,
                    y0 + 0.5 + i * (d - 1.0) / max(1, int(d // 1.8) - 1),
                    0,
                    0.07,
                    0.07,
                    0.28,
                    "yellow",
                    0,
                    0.006,
                )
            self.solid("rail_" + ("west" if e > 0 else "east"), x + e * 0.06, cy, 0.05, d - 0.5, 0.28)
        # name, map and posters
        middle = (lay.rack_x[0] + lay.rack_x[-1]) / 2
        g.sign(middle, y1 - 0.03, 3.28, 2.9, 0.60, self.sign("brand", signs.brand), (0, -1, 0))
        board = self.sign("box_sizes", signs.box_board, SIZES)
        g.box(x0 + 1.42, y1 - 0.02, 0.93, 2.14, 0.03, 1.44, "steel_blue")
        g.sign(x0 + 1.42, y1 - 0.037, 1.65, 2.10, 1.40, board, (0, -1, 0))
        racks = [
            (x, y + lay.block_length / 2, RACK_DEPTH, lay.block_length)
            for x in lay.rack_x
            for y in lay.block_y
        ]
        m = self.sign("map", signs.overview_map, (x0, y0, x1, y1), lay.zones, racks, lay.lines)
        ratio = (y1 - y0) / (x1 - x0) + 0.10
        g.sign(x0 + 0.03, 1.9, 1.75, 2.0, 2.0 * ratio, m, (1, 0, 0))
        self.stand(0.55, 1.45, m, ratio)
        posters = [
            self.sign("poster_5s", signs.table, "5S", "1 / 3", FIVE_S, first=0.17),
            self.sign("poster_wheels", signs.wheel_sheet, "2 / 3"),
            self.sign("poster_topics", signs.table, "ROS 2 TOPICS", "3 / 3", TOPICS),
        ]
        for i, m in enumerate(posters):
            dec.sign(x0 + 0.03, -1.7 - i * 1.05, 1.65, 0.80, 1.125, m, (1, 0, 0))

    def stand(self, x, y, material, ratio):
        """The map again, on a stand next to the start, turned to the robot."""
        g = self.main
        w = 1.0
        for q in (-1, 1):
            g.box(x + q * 0.46, y + 0.055, 0, 0.04, 0.04, 1.25, "steel_blue")
            g.box(x + q * 0.46, y + 0.055, 0, 0.06, 0.34, 0.02, "steel_blue")
        g.box(x, y + 0.02, 0.50, w + 0.04, 0.03, w * ratio + 0.04, "navy", 0, 0.006)
        g.sign(x, y + 0.004, 0.52 + w * ratio / 2, w, w * ratio, material, (0, -1, 0))
        g.box(x, y + 0.02, 0.10, 0.94, 0.03, 0.14, "navy")  # low board: the lidar sees the stand
        self.solid("map_stand", x, y + 0.02, 1.0, 0.08, 1.3, "steel")

    def build(self):
        self.building()
        self.storage()
        if self.s["missing_labels"] or self.s["dirty_labels"]:
            self.hide_labels()
        self.charger()
        self.receiving()
        self.packing()
        self.shipping()
        self.maintenance()
        self.testing()
        self.slope = None
        if self.s["deck"]:
            self.deck()
        self.barriers()
        self.floor_marks()
        self.zone_signs()
        return self


FIRST_SIGN_Y = 1.36
FIVE_S = [
    ("Sort", "Keep only what you need"),
    ("Set in order", "A place for everything"),
    ("Shine", "Clean is safe"),
    ("Standardize", "The same way every time"),
    ("Sustain", "Every day"),
]
TOPICS = [
    ("/cmd_vel", "TwistStamped: tells the robot to move"),
    ("/scan", "LaserScan: what the lidar sees"),
    ("/camera/image", "Image: what the front camera sees"),
    ("/odom", "Odometry: how far it drove"),
    ("/labels", "Detection2DArray: the boxes it can read"),
]
