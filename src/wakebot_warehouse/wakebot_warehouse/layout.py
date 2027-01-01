"""Where everything stands. Only numbers here, no shapes: easy to read and to change.

World coordinates: the robot starts at (0, 0) on the main road and looks along x. Plus y is on its left.
The material flows from left to right along the road:  receiving > storage > packing > shipping
"""

import math

ROAD_HALF = 0.80  # half width of the main road
RACK_DEPTH = 0.48
AISLE_PITCH = 2.00  # from rack to rack: leaves 1.5 m to drive
BAY = 1.30  # one rack section
LEVELS = (0.10, 0.52, 0.94)
FIRST_BAY = 1.75  # y where the racks begin
LINE_WIDTH = 0.06
TURN = 0.40  # radius of the guide line in curves

SORT_FIELD = (0.95, 0.85)  # the painted fields for sorting boxes, in the testing area

ZONE_COLORS = {  # of the signs on the wall, and of the same signs in the window
    "receiving": (70, 102, 138),
    "storage": (24, 42, 72),
    "packing": (92, 98, 108),
    "shipping": (52, 92, 130),
    "charging": (38, 112, 78),
    "testing": (208, 112, 44),
    "parking": (92, 98, 108),
    "maintenance": (112, 84, 60),
    "inspection": (92, 74, 120),
}

DECK = dict(height=0.36, ramp_x=11.2, ramp_y=-2.5, ramp_length=2.05, ramp_width=0.9)

DEFAULTS = dict(
    name="easy",
    title="Follow the line",
    seed=4,
    aisles=2,
    bays=3,
    blocks=1,
    light="day",
    line="full",
    closed_aisles=[],
    carts=0,
    deck=False,
    arrangement="organized",
    movable_boxes=4,
    movable_stops=[],
    missing_labels=0,
    dirty_labels=0,
    missions=[],
)


def arc(cx, cy, r, a, b, n=12):
    return [
        (
            cx + r * math.cos(math.radians(a + (b - a) * i / n)),
            cy + r * math.sin(math.radians(a + (b - a) * i / n)),
        )
        for i in range(n + 1)
    ]


class Layout:
    def __init__(self, settings):
        unknown = set(settings) - set(DEFAULTS)
        if unknown:
            raise ValueError(
                f"Unknown settings: {', '.join(sorted(unknown))}. You can use: {', '.join(DEFAULTS)}"
            )
        self.s = s = DEFAULTS | settings
        for key, low, high in (
            ("aisles", 1, 8),
            ("bays", 1, 6),
            ("blocks", 1, 2),
            ("carts", 0, 6),
            ("movable_boxes", 0, 6),
            ("missing_labels", 0, 999),
            ("dirty_labels", 0, 999),
        ):
            if not low <= s[key] <= high:
                raise ValueError(f"{key} must be from {low} to {high}")
        n = s["aisles"]
        self.block_length = s["bays"] * BAY
        # rack rows: x of each rack, and y where each block begins
        self.rack_x = [4.95 + AISLE_PITCH * i for i in range(n + 1)]
        self.block_y = [FIRST_BAY + b * (self.block_length + 1.9) for b in range(s["blocks"])]
        self.top = self.block_y[-1] + self.block_length  # end of the last block
        self.back_road = self.top + 0.95 if n > 2 else None  # a second road behind the racks
        self.cross_road = self.block_y[0] + self.block_length + 0.95 if s["blocks"] == 2 else None
        self.aisle_x = {"ABCDEFGH"[i]: self.rack_x[i] + AISLE_PITCH / 2 for i in range(n)}
        last = self.rack_x[-1]
        self.packing_x, self.shipping_x = last + 2.15, last + 5.05
        self.x0, self.x1 = -2.0, last + 6.75
        self.y0, self.y1 = (-7.0 if s["deck"] else -5.8), self.top + (1.9 if self.back_road else 1.6)
        self.stops = {
            f"{a}{b * s['bays'] + k + 1}": (x, y + BAY * (k + 0.5))
            for a, x in self.aisle_x.items()
            for b, y in enumerate(self.block_y)
            for k in range(s["bays"])
        }
        for key in ("movable_stops",):
            for stop in s[key]:
                if stop not in self.stops:
                    raise ValueError(
                        f"{key}: there is no stop {stop}. The first is A1, the last {list(self.stops)[-1]}"
                    )
        self.zones = self._zones()
        self.lines = self._lines()
        t = self.zone("testing")
        self.sort_fields = {g: (t["x"] - 2.05 + 1.10 * i, t["y"] - 1.45) for i, g in enumerate("ABC")}

    def _zones(self):
        s, z, y = self.s, [], ROAD_HALF + 0.35
        depth = min(4.6, self.top - y)

        def zone(name, kind, x, cy, w, h, goal):
            z.append(
                dict(
                    id=f"Z{len(z) + 1:02d}",
                    name=name,
                    kind=kind,
                    x=round(x, 3),
                    y=round(cy, 3),
                    size=[round(w, 3), round(h, 3)],
                    goal=[round(v, 4) for v in goal],
                )
            )

        up, down = math.pi / 2, -math.pi / 2
        zone("RECEIVING", "receiving", 2.35, y + depth / 2, 3.1, depth, (2.35, y + 1.0, up))
        half = (len(self.aisle_x) + 1) // 2
        names = list(self.aisle_x)
        groups = [[a] for a in names] if len(names) <= 2 else [names[:half], names[half:]]
        for g in groups:
            a, b = self.aisle_x[g[0]] - AISLE_PITCH / 2, self.aisle_x[g[-1]] + AISLE_PITCH / 2
            zone(
                "STORAGE " + ("-".join([g[0], g[-1]]) if len(g) > 1 else g[0]),
                "storage",
                (a + b) / 2,
                (self.block_y[0] + self.top) / 2,
                b - a,
                self.top - self.block_y[0],
                (self.aisle_x[g[0]], self.block_y[0] + BAY / 2, up),
            )
        zone("PACKING", "packing", self.packing_x, y + depth / 2, 2.7, depth, (self.packing_x, y + 0.8, up))
        zone(
            "SHIPPING", "shipping", self.shipping_x, y + depth / 2, 2.7, depth, (self.shipping_x, y + 0.8, up)
        )
        zone("CHARGING", "charging", 0.0, 0.0, 1.0, 1.0, (0, 0, 0))
        zone("TESTING AREA", "testing", 6.6, -y - 1.95, 5.6, 3.9, (4.6, -y - 0.7, down))
        zone("PARKING", "parking", 1.75, -y - 0.75, 2.3, 1.5, (1.2, -y - 0.75, down))
        if s["deck"]:
            zone("INSPECTION DECK", "inspection", 12.35, -5.65, 3.6, 2.2, (12.6, -5.65, 0))
        zone(
            "MAINTENANCE",
            "maintenance",
            self.shipping_x - 0.6,
            -y - 1.0,
            3.4,
            2.0,
            (self.shipping_x - 0.9, -y - 0.6, down),
        )
        return z

    def zone(self, kind):
        return next(z for z in self.zones if z["kind"] == kind)

    def _lines(self):
        """The guide line: the main road, and a branch into every place."""
        r, end = TURN, self.shipping_x
        out = [dict(name="road", points=[(-0.45, 0.0), (end + 0.6, 0.0)])]

        def branch(name, x, y, before=True):
            side = 1 if y > 0 else -1
            if before:
                curve = arc(x - r, side * r, r, -90 * side, 0)
            else:
                curve = arc(x + r, side * r, r, -90 * side, -180 * side)
            out.append(dict(name=name, points=[(round(a, 4), round(b, 4)) for a, b in curve + [(x, y)]]))

        for a, x in self.aisle_x.items():
            branch("aisle_" + a, x, self.back_road or self.top - 0.2)
        for kind in ("receiving", "packing", "shipping", "testing", "parking", "maintenance"):
            z = self.zone(kind)
            branch(kind, z["goal"][0], z["goal"][1] + (0.35 if z["goal"][1] > 0 else -0.35))
        if self.back_road:
            for name, y in (("back_road", self.back_road), ("cross_road", self.cross_road)):
                if y:
                    first, last = min(self.aisle_x.values()), max(self.aisle_x.values())
                    out.append(dict(name=name, points=[(first, y), (last, y)]))
        if self.s["deck"]:
            branch("deck", DECK["ramp_x"], DECK["ramp_y"])
        return out
