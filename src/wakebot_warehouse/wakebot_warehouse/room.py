"""What shiny surfaces reflect: a small picture of the hall in all six directions (a "cube map"), as a .dds file."""

import struct

import cv2
import numpy as np

# for each side of the cube: the way to the right, down and to the front of its picture
SIDES = (
    ((0, 0, -1), (0, -1, 0), (1, 0, 0)),
    ((0, 0, 1), (0, -1, 0), (-1, 0, 0)),
    ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
    ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    ((1, 0, 0), (0, -1, 0), (0, 0, 1)),
    ((-1, 0, 0), (0, -1, 0), (0, 0, -1)),
)


def hall(way, night):
    """The colour in one direction, in a hall with rows of lamps under the roof. way: x, y and z of the world, but z points down."""
    x, y, z = way[..., 0], -way[..., 2], way[..., 1]  # from here on: y is up
    up, down, wall = 2.6, 1.0, 11.0  # m from the eye to the roof, to the floor and to the walls
    side = np.minimum(wall / np.maximum(abs(x), 1e-6), wall / np.maximum(abs(z), 1e-6))
    roof, floor = up / np.maximum(y, 1e-6), down / np.maximum(-y, 1e-6)
    near = np.minimum(side, np.minimum(roof, floor))
    colour = np.empty((*x.shape, 3))
    high = np.clip((near * y + down) / (up + down), 0, 1)[..., None]
    colour[:] = np.array([0.42, 0.44, 0.45]) * (0.45 + 0.55 * high)  # walls, darker near the floor
    colour[near * y + down < 1.1] = (0.16, 0.13, 0.11)  # shelves stand all around
    is_roof = near == roof
    colour[near == floor] = (0.36, 0.36, 0.355)
    colour[is_roof] = (0.22, 0.225, 0.23)
    along, across = near * x, (near * z + 1.8) % 3.6 - 1.8
    lamp = is_roof & (abs(across) < 0.14) & (along % 3.0 < 2.6)
    if night:
        colour *= 0.07
        lamp &= np.floor(along / 3.0) % 3 == 0
    colour[lamp] = (9.0, 8.8, 8.3) if not night else (4.0, 3.0, 1.9)
    return colour


def write(path, night=False, n=128):
    """Numbers are 16 bit floats, because a lamp is much brighter than a white wall."""
    levels = int(np.log2(n)) + 1
    head = struct.pack(
        "<4s7I44x", b"DDS ", 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000 | 0x20000, n, n, n * 8, 0, levels
    )
    head += struct.pack("<2I6I", 32, 0x4, 113, 64, 0, 0, 0, 0)
    head += struct.pack("<5I", 0x8 | 0x1000 | 0x400000, 0x200 | 0xFC00, 0, 0, 0)
    out, s = [head], 3  # draw larger and shrink: smooth edges
    t = (np.arange(n * s) + 0.5) / (n * s) * 2 - 1
    u, v = np.meshgrid(t, t)
    for right, down, front in SIDES:
        way = np.array(front)[None, None] + u[..., None] * np.array(right) + v[..., None] * np.array(down)
        im = hall(way / np.linalg.norm(way, axis=2, keepdims=True), night).astype("f4")
        im = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA)
        for level in range(levels):
            m = max(1, n >> level)
            k = (
                im
                if level == 0
                else cv2.GaussianBlur(im, (0, 0), 0.6 * 2**level, borderType=cv2.BORDER_REPLICATE)
            )
            k = cv2.resize(k, (m, m), interpolation=cv2.INTER_AREA).reshape(m, m, 3)
            out.append(np.dstack([k, np.ones((m, m))]).astype("<f2").tobytes())
    with open(path, "wb") as f:
        f.write(b"".join(out))
