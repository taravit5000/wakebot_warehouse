"""Draws the signs, posters and box labels of the warehouse with Pillow."""

import os

from PIL import Image, ImageDraw, ImageFont

from .pictures import tag_picture

NAVY, STEEL, ORANGE, CONCRETE, SOFT_WHITE = (
    (24, 42, 72),
    (70, 102, 138),
    (208, 112, 44),
    (150, 152, 150),
    (238, 239, 236),
)
INK, GREY, PAPER = (28, 32, 38), (120, 126, 132), (246, 246, 242)
STICKERS = {"A": (172, 66, 56), "B": (206, 160, 52), "C": (58, 98, 152), "OK": (66, 128, 86)}

FONTS = os.path.join(os.path.dirname(__file__), "fonts")


def font(size, weight="Bold"):
    return ImageFont.truetype(os.path.join(FONTS, f"Inter-{weight}.otf"), int(size))


def fit(draw, text, width, size, weight="Bold"):
    """The biggest font up to `size` that keeps the text inside `width`."""
    while size > 8 and draw.textlength(text, font=font(size, weight)) > width:
        size -= max(1, size // 30)
    return font(size, weight)


def exit_sign(path, size=(520, 220)):
    """Emergency exit: white on green."""
    w, h = size
    im = Image.new("RGB", size, (0, 132, 82))
    d = ImageDraw.Draw(im)
    d.text((w * 0.36, h * 0.52), "EXIT", font=font(h * 0.52), fill=(255, 255, 255), anchor="mm")
    d.line([(w * 0.66, h * 0.5), (w * 0.88, h * 0.5)], fill=(255, 255, 255), width=int(h * 0.11))
    d.polygon([(w * 0.94, h * 0.5), (w * 0.82, h * 0.24), (w * 0.82, h * 0.76)], fill=(255, 255, 255))
    im.save(path)


def zone_sign(path, code, name, color, size=(1024, 256)):
    """White text on a calm colour: a big zone code and the zone name."""
    w, h = size
    im = Image.new("RGB", size, color)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, int(h * 1.12), h], fill=SOFT_WHITE)
    d.text((h * 0.56, h * 0.52), code, font=fit(d, code, h * 0.9, int(h * 0.5)), fill=color, anchor="mm")
    x = h * 1.12
    d.text(
        (x + (w - x) / 2, h * 0.52),
        name,
        font=fit(d, name, (w - x) * 0.88, int(h * 0.52)),
        fill=SOFT_WHITE,
        anchor="mm",
    )
    im.save(path)


def floor_letter(path, text, fill=(222, 166, 44), ink=INK, size=(384, 384)):
    im = Image.new("RGB", size, fill)
    d = ImageDraw.Draw(im)
    d.text(
        (size[0] / 2, size[1] * 0.52),
        text,
        font=fit(d, text, size[0] * 0.82, int(size[1] * 0.72)),
        fill=ink,
        anchor="mm",
    )
    im.save(path)


def brand(path, size=(2048, 420), back=(214, 217, 218)):
    """The name of the place, painted on the wall."""
    w, h = size
    im = Image.new("RGB", size, back)
    d = ImageDraw.Draw(im)
    name, words = "WAKEBOT WAREHOUSE", "LEARN ROBOTICS. NO HARDWARE REQUIRED."
    f = fit(d, name, w * 0.96, int(h * 0.6))
    d.text((w * 0.02, h * 0.40), name, font=f, fill=NAVY, anchor="lm")
    d.text((w * 0.024, h * 0.80), words, font=font(h * 0.135, "Medium"), fill=NAVY, anchor="lm")
    im.save(path)


def sheet(size, title, number=""):
    """A printed sheet like a technical drawing: a frame, and the title at the bottom.
    Gives the picture, the pen, the free area (left, top, right, bottom) and the width of a line."""
    w, h = size
    im = Image.new("RGB", size, PAPER)
    d = ImageDraw.Draw(im)
    m, t, pen = round(min(size) * 0.035), round(min(size) * 0.115), max(2, round(min(size) / 260))
    y, side = h - m - t, w - m - round(t * 1.7)
    d.rectangle([m, m, w - m, h - m], outline=INK, width=pen)
    d.line([(m, y), (w - m, y)], fill=INK, width=pen)
    d.line([(side, y), (side, h - m)], fill=INK, width=pen)
    room = side - m - t * 0.7
    d.text((m + t * 0.35, y + t * 0.5), title, font=fit(d, title, room, int(t * 0.48)), fill=INK, anchor="lm")
    d.text(((side + w - m) / 2, y + t * 0.5), number, font=font(t * 0.36, "Medium"), fill=INK, anchor="mm")
    return im, d, (m, m, w - m, y), pen


def table(path, title, number, rows, size=(640, 900), first=0.0):
    """A sheet with lines like a printed list. rows: (big, small). first: a column with numbers 1, 2, 3, this wide."""
    im, d, (x0, y0, x1, y1), pen = sheet(size, title, number)
    step, pad = (y1 - y0) / len(rows), size[0] * 0.045
    x = x0 + size[0] * first
    if first:
        d.line([(x, y0), (x, y1)], fill=INK, width=pen)
    for i, (big, small) in enumerate(rows):
        y = y0 + step * i
        if i:
            d.line([(x0, y), (x1, y)], fill=INK, width=pen)
        if first:
            d.text(((x0 + x) / 2, y + step * 0.52), str(i + 1), font=font(step * 0.52), fill=INK, anchor="mm")
        room = x1 - x - 2 * pad
        d.text(
            (x + pad, y + step * 0.36), big, font=fit(d, big, room, int(step * 0.32)), fill=INK, anchor="lm"
        )
        f = fit(d, small, room, int(step * 0.19), "Medium")
        d.text((x + pad, y + step * 0.70), small, font=f, fill=INK, anchor="lm")
    im.save(path)


def wheel_sheet(path, number="", size=(640, 900)):
    """How a robot with Mecanum wheels moves: the wheels from above, three movements and the four formulas."""
    im, d, (x0, y0, x1, y1), pen = sheet(size, "MECANUM WHEELS", number)
    w, h = size
    names = {"FL": (1, 1), "FR": (1, -1), "RL": (-1, 1), "RR": (-1, -1)}  # front or rear, left or right

    def robot(cx, cy, k, way=None):
        """cx, cy: the middle. k: pixels for one metre. way: (forward, left, turn), or None for the drawing with names."""
        d.rectangle([cx - 0.088 * k, cy - 0.16 * k, cx + 0.088 * k, cy + 0.16 * k], outline=INK, width=pen)
        for name, (front, left) in names.items():
            wx, wy = cx - left * 0.13 * k, cy - front * 0.10 * k
            a, b = 0.022 * k, 0.04 * k
            d.rectangle([wx - a, wy - b, wx + a, wy + b], fill=PAPER, outline=INK, width=pen)
            lean = -front * left  # seen from above, the rollers point to the middle
            if way is None:
                for i in range(-1, 2):
                    y = wy + i * b * 0.62
                    d.line([(wx - a, y + lean * a * 0.8), (wx + a, y - lean * a * 0.8)], fill=INK, width=pen)
                d.text((wx - left * 0.055 * k, wy), name, font=font(0.030 * k), fill=INK, anchor="mm")
            else:
                speed, out = way[0] - way[1] * left * front - way[2] * left, wx - left * a * 2.6
                d.line([(out, wy + speed * b * 1.2), (out, wy)], fill=INK, width=pen * 2)
                head = [(out, wy - speed * b * 1.4), (out - b * 0.6, wy), (out + b * 0.6, wy)]
                d.polygon(head, fill=INK)

    mid = (x0 + x1) / 2
    robot(mid, y0 + h * 0.192, w * 1.45)
    d.text((mid, y0 + h * 0.060), "FRONT", font=font(h * 0.024), fill=INK, anchor="mm")
    top = y0 + h * 0.385
    d.line([(x0, top), (x1, top)], fill=INK, width=pen)
    third = (x1 - x0) / 3
    for i, (word, way) in enumerate((("forward", (1, 0, 0)), ("left", (0, 1, 0)), ("turn left", (0, 0, 1)))):
        cx = x0 + third * (i + 0.5)
        if i:
            d.line([(cx - third / 2, top), (cx - third / 2, top + h * 0.225)], fill=INK, width=pen)
        robot(cx, top + h * 0.095, w * 0.50, way)
        d.text((cx, top + h * 0.200), word, font=font(h * 0.024, "Medium"), fill=INK, anchor="mm")
    top += h * 0.225
    d.line([(x0, top), (x1, top)], fill=INK, width=pen)
    lines = ("FL = (vx - vy - k w) / r", "FR = (vx + vy + k w) / r", "RL = (vx + vy - k w) / r")
    lines += ("RR = (vx - vy + k w) / r",)
    f = font(h * 0.034)
    for i, text in enumerate(lines):
        d.text((x0 + w * 0.045, top + h * (0.034 + 0.046 * i)), text, font=f, fill=INK, anchor="lm")
    d.text(
        (x0 + w * 0.045, top + h * 0.228),
        "k = 0.23 m    r = 0.04 m    w: turning, rad/s",
        font=font(h * 0.021, "Medium"),
        fill=INK,
        anchor="lm",
    )
    im.save(path)


def overview_map(path, bounds, zones, racks, lines, size=1000):
    """The plan of the building, made from the real layout, so it is always right."""
    x0, y0, x1, y1 = bounds
    im, d, (left, top, right, bottom), pen = sheet(
        (size, int(size * ((y1 - y0) / (x1 - x0) + 0.10))), "SITE PLAN"
    )
    pad = size * 0.022
    k = min((right - left - 2 * pad) / (x1 - x0), (bottom - top - 2 * pad) / (y1 - y0))
    ox, oy = (left + right - k * (x1 - x0)) / 2, (top + bottom - k * (y1 - y0)) / 2
    at = lambda x, y: (ox + (x - x0) * k, oy + (y1 - y) * k)
    box = lambda x, y, a, b: [*at(x - a / 2, y + b / 2), *at(x + a / 2, y - b / 2)]
    d.rectangle([*at(x0, y1), *at(x1, y0)], outline=INK, width=pen * 3)
    for r in racks:  # hatched, as shelves are on a real plan
        a, b, c, e = box(*r)
        d.rectangle([a, b, c, e], fill=PAPER, outline=INK, width=pen)
        y = b
        while y < e:
            d.line([(a, min(e, y + (c - a))), (c, y)], fill=INK, width=max(1, pen // 2))
            y += (c - a) * 0.8
    for line in lines:
        d.line([at(*p) for p in line["points"]], fill=(36, 92, 190), width=pen * 2)
    for z in zones:
        if z["kind"] != "storage":
            d.rectangle(box(z["x"], z["y"], *z["size"]), outline=INK, width=pen)
        x, y = at(z["x"], z["y"])
        if z["kind"] == "storage":  # above the shelves
            y = at(0, max(r[1] + r[3] / 2 for r in racks))[1] - size * 0.040
        if z["kind"] == "charging":  # beside the red dot
            x, y = x - size * 0.016, y + size * 0.055
        big, small = font(size * 0.030), fit(
            d, z["name"], max(1.9, z["size"][0]) * k * 0.92, int(size * 0.017), "Medium"
        )
        half = max(d.textlength(z["id"], font=big), d.textlength(z["name"], font=small)) / 2 + 3
        d.rectangle([x - half, y - size * 0.022, x + half, y + size * 0.031], fill=PAPER)
        d.text((x, y - size * 0.004), z["id"], font=big, fill=INK, anchor="mm")
        d.text((x, y + size * 0.021), z["name"], font=small, fill=INK, anchor="mm")
    r, f = size * 0.010, font(size * 0.017, "Medium")
    here = (right - d.textlength("you are here", font=f) - size * 0.030, (bottom + im.height - top) / 2)
    d.text((here[0] + 1.8 * r, here[1]), "you are here", font=f, fill=INK, anchor="lm")
    for x, y in (at(0, 0), here):
        d.ellipse([x - r, y - r, x + r, y + r], fill=(196, 40, 32))
    im.save(path)


def label(im, x, y, w, h, tag, code, group="", size="", lines=(), dirty=False):
    """One box label, 150 x 100 mm. Left: the tag for cameras. Right, for people: number, group, size and mass.
    dirty: a strip of tape covers a part of the tag, so no camera can read it."""
    d = ImageDraw.Draw(im)
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(247, 247, 244), outline=(196, 198, 198))
    side = int(h * 0.76) // 8 * 8
    im.paste(Image.fromarray(tag_picture(tag, side)).convert("RGB"), (x + int(h * 0.09), y + (h - side) // 2))
    left, right = x + int(h * 0.09) + side + int(h * 0.09), x + w - int(h * 0.05)
    wide = right - left
    d.text((left, y + h * 0.18), code, font=fit(d, code, wide, int(h * 0.17)), fill=INK, anchor="lm")
    if group:
        s = int(h * 0.24)
        top = y + int(h * 0.31)
        d.rectangle([left, top, left + s, top + s], fill=STICKERS[group])
        d.text((left + s / 2, top + s * 0.52), group, font=font(s * 0.72), fill=SOFT_WHITE, anchor="mm")
        d.text((left + s * 1.35, top + s * 0.52), size, font=font(s * 0.95), fill=INK, anchor="lm")
    if dirty:
        a, b = x + int(h * 0.02), y + int(h * 0.02)
        d.polygon(
            [(a, b + h * 0.55), (a + h * 0.55, b), (a + h * 0.80, b), (a, b + h * 0.80)], fill=(168, 138, 98)
        )
    for i, line in enumerate(lines):
        d.text(
            (left, y + h * (0.70 + 0.16 * i)),
            line,
            font=fit(d, line, wide, int(h * 0.12)),
            fill=INK,
            anchor="lm",
        )


def labels(path, boxes, sizes, light=None, columns=16, w=192, h=128):
    """All labels of a map in one picture. Returns {tag: (left, bottom, right, top)} as parts of the picture.

    light: {tag: brightness}, so that a label deep in a shelf does not glow."""
    items = [(0, ["CHARGER"])]
    for b in boxes:
        if b["tag"]:
            length, width, height, mass = sizes[b["size"]]
            text = [f"{length * 1000:.0f}x{width * 1000:.0f}x{height * 1000:.0f}", f"mm   {mass:g} kg"]
            items.append((b["tag"], [b["id"], b["group"], b["size"], text, b.get("dirty", False)]))
    rows = -(-len(items) // columns)
    im = Image.new("RGB", (columns * w, rows * h), (246, 246, 243))
    out = {}
    for i, (tag, args) in enumerate(items):
        x, y = (i % columns) * w, (i // columns) * h
        label(im, x, y, w, h, tag, *args)
        k = (light or {}).get(tag, 1.0)
        if k < 0.98:
            part = im.crop((x, y, x + w, y + h))
            im.paste(part.point(lambda v, k=k: int(v * k ** (1 / 2.2))), (x, y))
        out[tag] = (x / im.width, 1 - (y + h) / im.height, (x + w) / im.width, 1 - y / im.height)
    im.save(path)
    return out


def box_board(path, sizes, robot=(0.388, 0.205), size=(1500, 1000)):
    """The info board: every box drawn to the same scale, with its size and mass, next to the robot."""
    w, h = size
    im, d, _, pen = sheet(size, "BOX SIZES", "mm, kg")
    names = sorted(sizes, key=lambda n: sizes[n][0])
    c, s = 0.866, 0.5  # drawn from a corner, 30 degrees
    room = sum((sizes[n][0] + sizes[n][1]) * c for n in names) + robot[0]
    gap = 0.055 * w
    k = min(
        (w * 0.86 - gap * len(names)) / room,
        h * 0.44 / max(a * s + b * s + e for a, b, e, _ in sizes.values()),
    )
    base, x = h * 0.545, w * 0.07 + max(0, (w * 0.86 - gap * len(names) - room * k) / 2)
    front, side, top, tape = (196, 158, 114), (164, 128, 88), (214, 178, 134), (176, 140, 92)
    for n in names:
        a, b, e, mass = sizes[n]
        ox = x + b * c * k  # the corner that is nearest to you
        at = lambda u, v, z, ox=ox: (ox + (u - v) * c * k, base - (u + v) * s * k - z * k)
        d.polygon([at(0, 0, 0), at(a, 0, 0), at(a, 0, e), at(0, 0, e)], fill=front)
        d.polygon([at(0, 0, 0), at(0, b, 0), at(0, b, e), at(0, 0, e)], fill=side)
        d.polygon([at(0, 0, e), at(a, 0, e), at(a, b, e), at(0, b, e)], fill=top)
        d.polygon(
            [
                at(0, b / 2 - 0.025, e),
                at(a, b / 2 - 0.025, e),
                at(a, b / 2 + 0.025, e),
                at(0, b / 2 + 0.025, e),
            ],
            fill=tape,
        )
        for p, q in (((0, 0, 0), (0, 0, e)), ((0, 0, e), (a, 0, e)), ((0, 0, e), (0, b, e))):
            d.line([at(*p), at(*q)], fill=(120, 92, 60), width=3)
        f = font(h * 0.034, "Medium")
        px, py = at(a / 2, 0, 0)
        d.text((px + 0.030 * h, py + 0.030 * h), f"{a * 1000:.0f}", font=f, fill=INK, anchor="mm")
        px, py = at(0, b / 2, 0)
        d.text((px - 0.030 * h, py + 0.030 * h), f"{b * 1000:.0f}", font=f, fill=INK, anchor="mm")
        px, py = at(a, 0, e / 2)
        d.text((px + 0.012 * h, py), f"{e * 1000:.0f}", font=f, fill=INK, anchor="lm")
        middle = x + (a + b) * c * k / 2
        d.text((middle, h * 0.655), n, font=font(h * 0.085), fill=INK, anchor="mm")
        d.text((middle, h * 0.725), f"{mass:g} kg", font=font(h * 0.046), fill=INK, anchor="mm")
        x += (a + b) * c * k + gap
    # the robot, seen from the side
    a, e = robot[0] * k, robot[1] * k
    d.rectangle([x, base - e * 0.42, x + a, base - e * 0.20], fill=(58, 62, 68))
    d.rectangle([x + a * 0.16, base - e * 0.70, x + a * 0.80, base - e * 0.42], fill=(120, 126, 134))
    d.rectangle([x + a * 0.42, base - e, x + a * 0.60, base - e * 0.70], fill=(38, 41, 46))
    for u in (0.24, 0.76):
        r = 0.04 * k
        d.ellipse([x + a * u - r, base - 2 * r, x + a * u + r, base], fill=(24, 26, 30))
    d.text((x + a / 2, h * 0.660), "ROBOT", font=font(h * 0.046), fill=INK, anchor="mm")
    d.text(
        (x + a / 2, h * 0.725),
        f"{robot[0] * 1000:.0f} long",
        font=font(h * 0.036, "Medium"),
        fill=INK,
        anchor="mm",
    )
    d.text(
        (w * 0.5, h * 0.800),
        "2 S cover 1 M     2 M cover 1 L     4 L cover a Euro pallet",
        font=fit(
            d,
            "2 S cover 1 M     2 M cover 1 L     4 L cover a Euro pallet",
            w * 0.92,
            int(h * 0.040),
            "Medium",
        ),
        fill=INK,
        anchor="mm",
    )
    im.save(path)
