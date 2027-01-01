"""The boxes: their sizes, numbers and groups, and the product list. The sizes come from config/boxes.yaml."""

import csv
import math
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
SHELF_HEIGHT = 0.319  # m, free height between two shelves
SHELF_DEPTH = 0.45
GROUPS = "ABC"  # A: needed often, near the road. C: needed rarely, far away
CRATE = (0.40, 0.30, 0.213, 1.3)  # an open plastic crate, same grid
FIELDS = "id,tag,size,length_mm,width_mm,height_mm,mass_kg,friction,group,place,shelf,movable,model,x,y,z,yaw".split(
    ","
)


def settings_file():
    """config/boxes.yaml, in the source folder or where the package is installed."""
    near = os.path.join(HERE, "..", "config", "boxes.yaml")
    if os.path.isfile(near):
        return near
    from ament_index_python.packages import get_package_share_directory

    return os.path.join(get_package_share_directory("wakebot_warehouse"), "config", "boxes.yaml")


def load_sizes(path=None):
    """Returns ({"S": (length, width, height, mass), ...} in metres and kilograms, friction)."""
    path = path or settings_file()
    with open(path) as f:
        data = yaml.safe_load(f)
    friction, sizes = float(data.pop("friction", 0.5)), {}
    for name, s in data.items():
        length, width, height = (s[k] / 1000 for k in ("length", "width", "height"))
        if height > SHELF_HEIGHT or width > SHELF_DEPTH:
            raise ValueError(
                f"Box {name} does not fit on a shelf: at most {SHELF_DEPTH * 1000:.0f} mm wide "
                f"and {SHELF_HEIGHT * 1000:.0f} mm high ({path})"
            )
        if min(length, width, height, s["mass"]) <= 0:
            raise ValueError(f"Box {name}: every number must be larger than 0 ({path})")
        sizes[str(name)] = (max(length, width), min(length, width), height, float(s["mass"]))
    return sizes, friction


SIZES, FRICTION = load_sizes()


def text(size):
    """For people: '400 x 300 x 200 mm'"""
    return " x ".join(f"{v * 1000:.0f}" for v in SIZES[size][:3]) + " mm"


def grip_force(size, friction=FRICTION, safety=2.0):
    """How hard two fingers must press, each, to hold a box by friction: F = safety * m * g / (2 * friction)"""
    return safety * SIZES[size][3] * 9.81 / (2 * friction)


def facts(box, movable):
    """What the window shows when you click on a box: its label, as it is printed, and what the label does not say."""
    if box["size"] not in SIZES:
        return None
    length, width, height, mass = SIZES[box["size"]]
    bits = ""
    if box["tag"]:
        from .pictures import tag_picture  # only now: it loads OpenCV

        bits = "".join("1" if v else "0" for v in tag_picture(box["tag"], 8).ravel())
    return dict(
        name=box["id"],
        size=box["size"],
        group=box["group"],
        bits=bits,
        lines=[f"{length * 1000:.0f}x{width * 1000:.0f}x{height * 1000:.0f}", f"mm   {mass:g} kg"],
        rows=[
            ["Stands on", f"shelf {box['shelf']}" if box["shelf"] else "the floor"],
            ["Gripper needs", f"2 x {grip_force(box['size']):.0f} N"],
            ["Loose", "yes" if movable else "no, part of the shelf"],
        ],
    )


def at_point(boxes, moving, x, y, z, near=0.03):
    """The box at this point of the hall, or None. moving: {name: (x, y, z of the middle, turn)} of the loose boxes."""
    for b in boxes:
        name = b["id"].lower().replace("-", "_")
        length, width, height, _ = SIZES[b["size"]]
        bx, by, bz, turn = b["at"]
        if name in moving:
            bx, by, bz, turn = moving[name]
            bz -= height / 2
        c, s = math.cos(turn), math.sin(turn)
        u, v = (x - bx) * c + (y - by) * s, -(x - bx) * s + (y - by) * c
        if abs(u) < length / 2 + near and abs(v) < width / 2 + near and -near < z - bz < height + near:
            return b
    return None


def rows(boxes, moving):
    """The product list: one row for each box."""
    real = {m.get("tag"): m for m in moving}
    for b in boxes:
        length, width, height, mass = SIZES[b["size"]]
        m = real.get(b["tag"])
        yield dict(
            id=b["id"],
            tag=b["tag"],
            size=b["size"],
            length_mm=round(length * 1000),
            width_mm=round(width * 1000),
            height_mm=round(height * 1000),
            mass_kg=mass,
            friction=FRICTION,
            group=b["group"],
            place=b["place"],
            shelf=b["shelf"] or "",
            movable="yes" if m else "no",
            model=m["name"] if m else "",
            x=round(b["at"][0], 3),
            y=round(b["at"][1], 3),
            z=round(b["at"][2], 3),
            yaw=round(b["at"][3], 3),
        )


def write_list(path, boxes, moving):
    """products.csv: opens in a spreadsheet, and in Python with csv or pandas."""
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows(boxes, moving))
