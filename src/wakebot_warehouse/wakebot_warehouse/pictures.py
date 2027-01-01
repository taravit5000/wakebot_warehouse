"""Makes the pictures (textures) of the warehouse with numpy and OpenCV: concrete, cardboard, painted steel, wood, box labels."""

import cv2
import numpy as np

from .shade import DARKEST, LEVELS, brightness


def noise(h, w, cell, rng):
    g = rng.random((max(2, int(h / cell) + 2), max(2, int(w / cell) + 2))).astype("f4")
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)[:h, :w]


def cloud(h, w, cells, rng):
    x = sum(noise(h, w, c, rng) * a for c, a in cells)
    x -= x.mean()
    return x / x.std()


def rgb(col, x):
    return np.clip(np.array(col[::-1], "f4")[None, None] * x[..., None], 0, 255).astype("u1")


def save(path, im):
    cv2.imwrite(path, im, [cv2.IMWRITE_JPEG_QUALITY, 90] if path.endswith(".jpg") else [])


def bands(path, im):
    """The picture LEVELS times side by side, from dark to bright. Every face of a shape takes the one that fits its light."""
    save(path, np.concatenate([(im * brightness(k) ** (1 / 2.2)).astype("u1") for k in range(LEVELS)], 1))


def ramp(path, colour, streaks=None, rows=64):
    """One material from dark (bottom) to bright (top). colour: 0 to 255. streaks: their brightness, from left to right."""
    v = np.clip(((np.arange(rows) + 0.5) / rows - 0.03) / 0.94, 0, 1)
    x = (DARKEST + (1 - DARKEST) * v)[:, None] ** (1 / 2.2)
    save(path, rgb(colour, x * (np.ones((1, 8)) if streaks is None else streaks[None]))[::-1])


def streaks(scales, n=512, seed=1):
    """Random brightness around 1 that repeats without a seam. scales: [(length in points, strength)]"""
    r, x, f = np.random.default_rng(seed), np.ones(n), np.fft.rfftfreq(n)
    for length, strength in scales:
        y = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) * np.exp(-0.5 * (f * length * 2.5) ** 2), n)
        x += strength * (y - y.mean()) / y.std()
    return x


def floor(path, path_gloss, w_m, h_m, light, feet, lanes, px=300, seed=1):
    """Old, swept concrete. light: small picture of the brightness, bottom row first. feet: (x, y, w, h) of everything that touches
    the floor, in metres from the lower left corner. lanes: where wheels drive. The gloss picture says where the floor is worn.
    """
    W, H = int(w_m * px), int(h_m * px)
    s = max(W, H) / 4096
    if s > 1:
        W, H = int(W / s), int(H / s)
    k = W / w_m
    r = np.random.default_rng(seed)
    x = (
        1
        + 0.034 * cloud(H, W, ((k * 2.2, 1), (k * 0.7, 0.8), (k * 0.2, 0.5), (k * 0.05, 0.35)), r)
        + 0.020 * r.standard_normal((H, W)).astype("f4")
    )
    for i in range(int(w_m // 3) + 1):  # every concrete slab dried a little different
        for j in range(int(h_m // 3) + 1):
            x[int(j * 3 * k) : int((j + 1) * 3 * k), int(i * 3 * k) : int((i + 1) * 3 * k)] *= 1 + r.uniform(
                -0.028, 0.028
            )
    stain = np.clip(cloud(H, W, ((k * 0.45, 1), (k * 0.16, 0.5)), r) - 1.15, 0, 1.2)
    x -= 0.05 * stain
    p = r.random((H, W)) > 0.9996
    x -= 0.25 * cv2.GaussianBlur(p.astype("f4"), (0, 0), 1.0) * 6.28  # small pits
    marks = np.zeros((H, W), "u1")
    for a, b, c, d in lanes:  # tyre marks
        for _ in range(26):
            y0, y1 = r.uniform(b, d, 2)
            q = (
                np.array(
                    [
                        [a + (c - a) * t, y0 + (y1 - y0) * (3 * t * t - 2 * t**3) + 0.03 * np.sin(5 * t + y0)]
                        for t in np.linspace(r.uniform(0, 0.5), r.uniform(0.5, 1), 40)
                    ]
                )
                * k
            )
            t = np.zeros((H, W), "u1")
            cv2.polylines(
                t, [np.int32(q)], False, int(r.integers(60, 255)), int(max(1, k * r.uniform(0.012, 0.03)))
            )
            marks = np.maximum(marks, t)
    marks = cv2.GaussianBlur(marks, (0, 0), 1.2)
    x -= 0.05 / 255 * marks
    dull = (
        0.055
        + 0.03 * np.clip(cloud(H, W, ((k * 1.2, 1), (k * 0.3, 0.6)), r), 0, 2)
        + 0.12 * stain
        + 0.10 / 255 * marks
    )
    small = cv2.resize(dull.astype("f4"), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    cv2.imwrite(path_gloss, np.clip(small * 255, 0, 255).astype("u1")[::-1])
    for t in np.arange(3, w_m, 3):
        x[:, int(t * k) : int(t * k) + 2] *= 0.72  # saw cuts
    for t in np.arange(3, h_m, 3):
        x[int(t * k) : int(t * k) + 2] *= 0.72
    x *= np.clip(cv2.resize(light, (W, H), interpolation=cv2.INTER_CUBIC), 0.05, 1.1) ** (1 / 2.2)
    x *= 1 - 0.34 * contact(feet, W, H, k)
    save(path, rgb((160, 160, 157), x)[::-1])


def contact(feet, W, H, k):
    """The thin dark edge where something heavy stands on the floor."""
    t = np.zeros((H, W), "f4")
    for a, b, w, h in feet:
        cv2.rectangle(t, (int(a * k), int(b * k)), (int((a + w) * k), int((b + h) * k)), 1.0, -1)
    return 0.6 * cv2.GaussianBlur(t, (0, 0), max(0.6, k * 0.012)) + 0.4 * cv2.GaussianBlur(
        t, (0, 0), k * 0.045
    )


def painted(col, holes=False, seed=3):
    """Painted steel with small scratches. holes: the slots of a rack post."""
    r = np.random.default_rng(seed)
    n = 256
    x = 1 + 0.03 * cloud(n, n, ((90, 1), (20, 0.5)), r) + 0.012 * r.standard_normal((n, n))
    im = rgb(col, x)
    for _ in range(14):
        a = r.integers(0, n, 2)
        b = a + r.integers(-26, 26, 2)
        cv2.line(
            im,
            a.tolist(),
            b.tolist(),
            tuple(int(v) for v in np.clip(np.array(col[::-1]) * 0.5 + 110, 0, 255)),
            1,
            cv2.LINE_AA,
        )
    if holes:
        for y in range(16, n, 32):
            cv2.ellipse(im, (n // 2, y), (22, 8), 0, 0, 360, (16, 14, 12), -1, cv2.LINE_AA)
    return im


def wall(path, length, height, light, px=150, seed=4):
    """White steel panels, 1 m wide, with dust near the floor. light: small picture of the brightness, bottom row first."""
    r = np.random.default_rng(seed)
    px = min(px, 4096 / length)
    W, H = int(length * px), int(height * px)
    x = 1 + 0.010 * cloud(H, W, ((px * 0.8, 1), (px * 0.18, 0.4)), r) + 0.006 * r.standard_normal((H, W))
    y = (np.arange(H)[:, None] + 0.5) / px
    x = x * (1 - 0.18 * np.exp(-y / 0.14) - 0.05 * np.exp(-y / 0.9))
    u = (np.arange(W) + 0.5) / px
    panel = np.floor(u).astype(int)
    x *= (1 + r.uniform(-0.012, 0.012, panel.max() + 1))[panel]
    edge = u % 1.0
    x[:, edge < 1.2 / px] *= 0.62
    x[:, (edge >= 1.2 / px) & (edge < 2.4 / px)] *= 1.04
    rib = np.abs((u * 8 + 0.5) % 1 - 0.5) / 8
    x[:, rib < 0.6 / px] *= 0.95
    x *= np.clip(cv2.resize(light, (W, H), interpolation=cv2.INTER_CUBIC), 0.05, 1.1) ** (1 / 2.2)
    save(path, rgb((214, 217, 218), x)[::-1])


def hazard():
    n = 256
    y, x = np.mgrid[:n, :n]
    im = np.where((((x + y) // 64) % 2)[..., None] == 0, np.uint8([24, 186, 240]), np.uint8([26, 24, 22]))
    r = np.random.default_rng(5)
    return np.clip(im * (1 + 0.03 * cloud(n, n, ((60, 1), (14, 0.5)), r))[..., None], 0, 255).astype("u1")


def tread(path, path_n):
    """Steel floor plate with raised bars, and its surface map."""
    n = 512
    h = np.zeros((n, n), "f4")
    for i in range(8):
        for j in range(8):
            c = (int((i + 0.5) * 64), int((j + 0.5) * 64))
            for dx in (-n, 0, n):
                for dy in (-n, 0, n):
                    cv2.ellipse(
                        h,
                        (c[0] + dx, c[1] + dy),
                        (26, 6),
                        45 if (i + j) % 2 else -45,
                        0,
                        360,
                        1.0,
                        -1,
                        cv2.LINE_AA,
                    )
    h = cv2.GaussianBlur(h, (0, 0), 2)
    r = np.random.default_rng(6)
    save(path, rgb((150, 153, 156), 0.80 + 0.30 * h + 0.05 * cloud(n, n, ((120, 1), (20, 0.5), (4, 0.3)), r)))
    gx, gy = np.gradient(h, axis=1) * 5, np.gradient(h, axis=0) * 5
    m = np.dstack([np.ones_like(h), gy, -gx])
    m /= np.linalg.norm(m, axis=2, keepdims=True)
    save(path_n, ((m * 0.5 + 0.5) * 255).astype("u1"))


def barrier():
    n = 256
    y, x = np.mgrid[:n, :n]
    return np.where((((x + y) // 64) % 2)[..., None] == 0, np.uint8([48, 58, 176]), np.uint8([234, 236, 236]))


def tag_picture(number, size):
    """One AprilTag (family 36h11), which OpenCV can read without any training."""
    a = cv2.aruco
    draw = (
        a.generateImageMarker if hasattr(a, "generateImageMarker") else a.drawMarker
    )  # OpenCV 4.6 in Ubuntu 24.04
    im = draw(a.getPredefinedDictionary(a.DICT_APRILTAG_36h11), number, 8)
    return cv2.resize(im, (size, size), interpolation=cv2.INTER_NEAREST)


def ball(path):
    """An orange play ball with two dark seams and some dust."""
    r = np.random.default_rng(9)
    H, W = 256, 512
    x = 1 + 0.05 * cloud(H, W, ((90, 1), (24, 0.5)), r) + 0.03 * r.standard_normal((H, W))
    im = rgb((214, 96, 34), x)
    for u in range(0, W, W // 4):
        im[:, max(0, u - 3) : u + 3] = (26, 24, 24)
    im[H // 2 - 3 : H // 2 + 3] = (26, 24, 24)
    save(path, im)
