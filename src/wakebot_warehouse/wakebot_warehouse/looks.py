"""How everything looks: colours, surfaces and pictures."""

import math

import numpy as np

from . import pictures as pic
from . import room

STREAKS = {  # wood and cardboard have fine lines: (length in millimetres, strength)
    "wood": ((60, 0.05), (12, 0.06), (3, 0.05)),
    "card": ((120, 0.012), (20, 0.006), (2, 0.010)),
}

# name: (colour, roughness, metalness, picture, options)
# A colour without a picture gets its light and shade from a "ramp" (see shapes.py). Options:
#   how: bands or middle, for patterns     plain: no shade     glow: a lamp     clear: transparent     streaks: see above
#   normal, gloss: pictures of the fine surface (not used in LOW graphics)
LOOKS = {
    "floor": ((1, 1, 1), 0.06, 0, "floor.jpg", {"gloss": "floor_gloss.png"}),
    "wall_north": ((1, 1, 1), 0.75, 0, "wall_north.jpg", {}),
    "wall_south": ((1, 1, 1), 0.75, 0, "wall_south.jpg", {}),
    "wall_west": ((1, 1, 1), 0.75, 0, "wall_west.jpg", {}),
    "wall_east": ((1, 1, 1), 0.75, 0, "wall_east.jpg", {}),
    "ceiling": ((0.60, 0.62, 0.64), 0.9, 0, None, {"plain": 1}),
    "lamp": ((1, 0.99, 0.95), 0.5, 0, None, {"glow": 1}),
    "lamp_off": ((0.42, 0.43, 0.44), 0.5, 0, None, {"plain": 1}),
    "post": ((1, 1, 1), 0.45, 0.1, "post.jpg", {"how": "middle"}),
    "navy": ((0.020, 0.052, 0.155), 0.42, 0.1, None, {}),
    "orange": ((0.62, 0.155, 0.027), 0.42, 0.1, None, {}),
    "steel_blue": ((0.050, 0.110, 0.200), 0.45, 0.1, None, {}),
    "sign_back": ((0.010, 0.020, 0.045), 0.5, 0, None, {"plain": 1}),
    "yellow": ((0.62, 0.36, 0.012), 0.45, 0, None, {}),
    "red": ((0.36, 0.012, 0.010), 0.35, 0, None, {}),
    "hazard": ((1, 1, 1), 0.55, 0, "hazard.jpg", {"how": "bands"}),
    "barrier": ((1, 1, 1), 0.5, 0, "barrier.jpg", {"how": "bands"}),
    "deck": ((0.28, 0.30, 0.32), 0.42, 0.45, None, {}),
    "steel": ((0.30, 0.32, 0.35), 0.35, 0.55, None, {}),
    "grey": ((0.095, 0.105, 0.115), 0.6, 0, None, {}),
    "black": ((0.010, 0.010, 0.012), 0.6, 0, None, {}),
    "white": ((0.70, 0.72, 0.71), 0.6, 0, None, {}),
    "door": ((0.46, 0.50, 0.53), 0.45, 0.1, None, {}),
    "table": ((0.50, 0.36, 0.21), 0.55, 0, None, {}),
    "wood": ((0.45, 0.285, 0.135), 0.88, 0, None, {"streaks": "wood"}),
    "ramp": ((0.42, 0.44, 0.45), 0.85, 0, "tread.jpg", {"normal": "tread_n.png"}),
    "card0": ((0.475, 0.290, 0.140), 0.92, 0, None, {"streaks": "card"}),
    "card1": ((0.400, 0.238, 0.112), 0.92, 0, None, {"streaks": "card"}),
    "card2": ((0.540, 0.340, 0.172), 0.92, 0, None, {"streaks": "card"}),
    "tape": ((0.40, 0.245, 0.090), 0.35, 0, None, {}),
    "tote_blue": ((0.012, 0.050, 0.170), 0.48, 0, None, {}),
    "tote_grey": ((0.090, 0.115, 0.145), 0.48, 0, None, {}),
    "labels": ((1, 1, 1), 0.7, 0, "labels.png", {}),
    "line": ((0.0, 0.055, 0.46), 0.55, 0, None, {}),
    "paint_yellow": ((0.66, 0.39, 0.025), 0.6, 0, None, {}),
    "paint_white": ((0.66, 0.66, 0.63), 0.6, 0, None, {}),
    "paint_green": ((0.025, 0.200, 0.085), 0.6, 0, None, {}),
    "light_green": ((0.15, 0.95, 0.45), 0.4, 0, None, {"glow": 1}),
    "light_amber": ((1.0, 0.55, 0.12), 0.4, 0, None, {"glow": 1}),
    "light_red": ((0.95, 0.10, 0.06), 0.4, 0, None, {"glow": 1}),
    "screen_glow": ((0.10, 0.20, 0.30), 0.3, 0, None, {"glow": 1}),
    "plate": ((1, 1, 1), 0.38, 0.5, "tread.jpg", {"normal": "tread_n.png"}),
    "water": ((0.03, 0.10, 0.16), 0.03, 0.1, None, {"clear": 0.66, "plain": 1}),
    "drum": ((0.042, 0.122, 0.270), 0.38, 0.25, None, {}),
    "ball": ((1, 1, 1), 0.55, 0, "ball.jpg", {}),
}


def styles():
    """{material: how it gets its light}. Materials that are not in the list keep their picture as it is."""
    out = {}
    for name, (_, _, _, picture, opt) in LOOKS.items():
        if "how" in opt:
            out[name] = opt["how"]
        elif picture is None and not opt.keys() & {"plain", "glow"}:
            out[name] = "ramp"
    return out


def look(material):
    """(colour, roughness, metalness, picture, options). A sign has its own picture."""
    if material not in LOOKS:
        return (1, 1, 1), 0.65, 0, material + ".png", {}
    colour, rough, metal, picture, opt = LOOKS[material]
    if picture is None and not opt.keys() & {"plain", "glow"}:
        return (1, 1, 1), rough, metal, f"ramp_{material}.png", opt
    return colour, rough, metal, picture, opt


def write(world, folder, shade):
    """Makes all pictures of one map."""
    lay, seed = world.layout, world.s["seed"]
    for name, (draw, args, kw) in world.pictures.items():
        draw(f"{folder}/sign_{name}.png", *args, **kw)
    for i, (name, (colour, _, _, picture, opt)) in enumerate(LOOKS.items()):
        if picture is None and not opt.keys() & {"plain", "glow"}:
            srgb = np.array(colour) ** (1 / 2.2) * 255
            lines = pic.streaks(STREAKS[opt["streaks"]], seed=i) if "streaks" in opt else None
            pic.ramp(f"{folder}/ramp_{name}.png", srgb, lines)
    # the floor and the walls have their own picture, with light, shade and traces of work
    x0, y0, w, d = lay.x0, lay.y0, lay.x1 - lay.x0, lay.y1 - lay.y0
    feet = [
        (x - x0 - a / 2, y - y0 - b / 2, a, b)
        for x, y, z, a, b, h, turn in (upright(*k) for k in world.main.blocks)
        if z < 0.03 and h > 0.02 and min(a, b) > 0.03
    ]
    lanes = [(0.2 - x0, -0.6 - y0, w - 0.6, 0.6 - y0)]
    light = shade.picture((x0, y0, 0), (1, 0, 0), (0, 1, 0), w, d)
    pic.floor(f"{folder}/floor.jpg", f"{folder}/floor_gloss.png", w, d, light, feet, lanes, seed=seed)
    high = world.WALL
    for i, (name, corner, right, length) in enumerate(
        (
            ("north", (x0, y0 + d, 0), (1, 0, 0), w),
            ("south", (x0 + w, y0, 0), (-1, 0, 0), w),
            ("west", (x0, y0, 0), (0, 1, 0), d),
            ("east", (x0 + w, y0 + d, 0), (0, -1, 0), d),
        )
    ):
        light = shade.picture(corner, right, (0, 0, 1), length, high, 0.06)
        pic.wall(f"{folder}/wall_{name}.jpg", length, high, light, seed=i)
    pic.bands(f"{folder}/post.jpg", pic.painted((34, 62, 112), True))
    pic.bands(f"{folder}/hazard.jpg", pic.hazard())
    pic.bands(f"{folder}/barrier.jpg", pic.barrier())
    pic.tread(f"{folder}/tread.jpg", f"{folder}/tread_n.png")
    pic.ball(f"{folder}/ball.jpg")
    room.write(f"{folder}/room.dds", world.night)


def upright(x, y, z, a, b, h, turn):
    """The same block without a turn: large enough to cover the turned one."""
    c, s = abs(math.cos(turn)), abs(math.sin(turn))
    return x, y, z, a * c + b * s, a * s + b * c, h, 0.0
