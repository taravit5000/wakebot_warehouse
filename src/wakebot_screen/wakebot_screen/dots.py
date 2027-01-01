"""Pictures for the 64 x 37 dot screen. Plain Python, no ROS.

Each screen is a function that fills a dict {(column, row): (red, green, blue)}.
Row 0 is at the top. Dots that are not in the dict are off.
To add your own screen, write a function like the ones below and add it to SCREENS.
"""

import math

W, H = 64, 37
WHITE, RED = (255, 255, 255), (255, 0, 0)
LEFT, RIGHT, EYE_Y = 17.5, 45.5, 13

# Small letters, 5 dots high
SMALL = {
    "A": "010 101 111 101 101",
    "B": "110 101 110 101 110",
    "C": "011 100 100 100 011",
    "D": "110 101 101 101 110",
    "E": "111 100 110 100 111",
    "F": "111 100 110 100 100",
    "G": "011 100 101 101 011",
    "H": "101 101 111 101 101",
    "I": "111 010 010 010 111",
    "J": "001 001 001 101 010",
    "K": "101 101 110 101 101",
    "L": "100 100 100 100 111",
    "M": "10001 11011 10101 10001 10001",
    "N": "1001 1101 1011 1001 1001",
    "O": "111 101 101 101 111",
    "P": "110 101 110 100 100",
    "Q": "111 101 101 111 001",
    "R": "110 101 110 101 101",
    "S": "011 100 010 001 110",
    "T": "111 010 010 010 010",
    "U": "101 101 101 101 111",
    "V": "101 101 101 101 010",
    "W": "10001 10001 10101 11011 10001",
    "X": "101 101 010 101 101",
    "Y": "101 101 010 010 010",
    "Z": "111 001 010 100 111",
    " ": "00 00 00 00 00",
    "!": "1 1 1 0 1",
    ".": "0 0 0 0 1",
    "/": "001 001 010 100 100",
    "-": "000 000 111 000 000",
    "0": "111 101 101 101 111",
    "1": "010 110 010 010 111",
    "2": "110 001 010 100 111",
    "3": "110 001 010 001 110",
    "4": "101 101 111 001 001",
    "5": "111 100 110 001 110",
    "6": "011 100 111 101 111",
    "7": "111 001 010 010 010",
    "8": "111 101 111 101 111",
    "9": "111 101 111 001 110",
}
# Big letters and numbers, 7 dots high
BIG = {
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    "%": "11001 11001 00010 00100 01000 10011 10011",
    ".": "0 0 0 0 0 0 1",
    " ": "000 000 000 000 000 000 000",
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
}


def grey(level):
    return (level, level, level)


def text_width(text, font=SMALL, size=1):
    return sum((len(font.get(c, font[" "]).split()[0]) + 1) * size for c in text) - size


def write(on, text, x, y, color=WHITE, font=SMALL, size=1):
    for ch in text:
        rows = font.get(ch, font[" "]).split()
        for j, row in enumerate(rows):
            for i, bit in enumerate(row):
                if bit == "1":
                    for a in range(size):
                        for b in range(size):
                            on[(x + i * size + a, y + j * size + b)] = color
        x += (len(rows[0]) + 1) * size


def frame(on, word, state, color=WHITE):
    """The battery, one word and the name, which every screen has."""
    write(on, word, 2, 31, color)
    write(on, state.name, W - 2 - text_width(state.name), 31)
    full = round(state.battery / 10)
    for k in range(10):
        c = (RED if state.battery <= 20 else WHITE) if k < full else grey(90)
        on[(2 + k, 1)] = on[(2 + k, 2)] = c
    return on


def ellipse(on, cx, cy, rx, ry, color=WHITE, ring=0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 2)):
        for x in range(max(0, int(cx - rx)), min(W, int(cx + rx) + 2)):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                if not ring or ((x - cx) / (rx - ring)) ** 2 + ((y - cy) / (ry - ring)) ** 2 >= 1:
                    on[(x, y)] = color


def arc(on, x0, x1, y, height, color=WHITE):
    x0, x1 = round(x0), round(x1)
    for x in range(x0, x1 + 1):
        yy = round(y + height * math.sin(math.pi * (x - x0) / (x1 - x0)))
        on[(x, yy)] = on[(x, yy + 1)] = color


def cheeks(on):
    for x in (8, 9, 10, 53, 54, 55):
        on[(x, 22)] = on[(x, 23)] = RED


def eyes(on, dx, t):
    blink = max(0.0, 1 - 1.1 * math.exp(-((((t % 3.4) - 3.0) / 0.09) ** 2)))
    for c in (LEFT, RIGHT):
        if blink < 0.18:
            for x in range(-5, 6):
                on[(round(c + dx) + x, EYE_Y + 1)] = WHITE
        else:
            ellipse(on, c + dx, EYE_Y, 5.2, max(1.2, 7.2 * blink))


def bar(on, x0, x1, y0, y1, color=WHITE):
    for x in range(round(x0), round(x1) + 1):
        for y in range(round(y0), round(y1) + 1):
            on[(x, y)] = color


# ---- faces for work: one for each status of the robot. White, and red only when something is wrong ----
def idle(s, t):
    """Nothing to do: calm, half closed eyes."""
    on = {}
    blink = t % 5.2 > 5.0
    for c in (LEFT, RIGHT):
        ellipse(on, c, EYE_Y + 1, 5.2, 0.8 if blink else 3.4)
        if not blink:
            for x in range(-5, 6):  # the eyelid
                for y in range(-4, 0):
                    on.pop((round(c) + x, EYE_Y + 1 + y), None)
    bar(on, 28, 35, 24, 24)
    return frame(on, "IDLE", s)


def ready(s, t):
    on = {}
    eyes(on, 0, t)
    arc(on, 24, 40, 22, 4)
    return frame(on, "READY", s)


def navigating(s, t):
    """The eyes look where the robot goes, and the dots run in the same direction."""
    on, dx, dy = {}, 0.0, 0.0
    if s.speed > 0.02:
        dx, dy = -6 * s.vy / s.speed, -2 * s.vx / s.speed
    elif abs(s.wz) > 0.1:
        dx = -5 if s.wz > 0 else 5
    for c in (LEFT, RIGHT):
        ellipse(on, c + dx, EYE_Y + dy, 5.2, 6.6)
    way = 1 if dx >= 0 else -1
    for k in range(3):
        level = 255 if int(t * 5) % 3 == (k if way > 0 else 2 - k) else 110
        bar(on, 25 + 6 * k, 26 + 6 * k, 24, 25, grey(level))
    return frame(on, "DRIVING", s)


def searching(s, t):
    """The eyes follow the moving camera."""
    on = {}
    side = max(-1.0, min(1.0, -s.pan / 1.57)) if abs(s.pan) > 0.1 else 0.7 * math.sin(2.2 * t)
    for c in (LEFT, RIGHT):
        ellipse(on, c, EYE_Y, 7.2, 7.2, ring=1.6)
        ellipse(on, c + 3.6 * side, EYE_Y - 2.5 * min(1.0, s.tilt), 2.6, 2.6)
    x = 23 + round(16 * (0.5 + 0.5 * math.sin(3 * t)))
    bar(on, 22, 41, 24, 24, grey(90))
    bar(on, x, x + 2, 24, 24)
    return frame(on, "SEARCH", s)


def detected(s, t):
    """A box with a tick, and its number."""
    on = {}
    for x in range(8, 27):
        on[(x, 8)] = on[(x, 25)] = WHITE
    for y in range(8, 26):
        on[(8, y)] = on[(26, y)] = WHITE
    for x in range(15, 20):
        for y in range(8, 13):
            on[(x, y)] = grey(120)
    for k in range(4):
        for d in (0, 1):
            on[(12 + k, 17 + k + d)] = WHITE
    for k in range(7):
        for d in (0, 1):
            on[(16 + k, 19 - k + d)] = WHITE
    number = s.text.split("-")[-1][:3] or "OK"
    write(on, number, 29, 10, font=BIG, size=2)
    return frame(on, "FOUND", s)


def waiting(s, t):
    """Something is in the way, but it will probably move."""
    on = {}
    for c in (LEFT, RIGHT):
        ellipse(on, c, EYE_Y, 5.2, 6.6)
        ellipse(on, c, EYE_Y - 2.5, 2.0, 2.0, (0, 0, 0))
    for k in range(3):
        bar(on, 25 + 6 * k, 26 + 6 * k, 24, 25, WHITE if int(t * 2) % 4 > k else grey(70))
    return frame(on, "WAITING", s)


def charging(s, t):
    """A large battery that fills up."""
    on = {}
    for x in range(12, 50):
        on[(x, 7)] = on[(x, 25)] = WHITE
    for y in range(7, 26):
        on[(12, y)] = on[(49, y)] = WHITE
    bar(on, 50, 52, 12, 20)
    full = s.battery / 100 * 34
    for x in range(34):
        if x < full:
            bar(on, 14 + x, 14 + x, 9, 23)
        elif x < full + 5 * (t % 1.5):
            bar(on, 14 + x, 14 + x, 9, 23, grey(70))
    return frame(on, "CHARGE", s)


def done(s, t):
    on = {}
    for c in (LEFT, RIGHT):
        arc(on, c - 6, c + 6, 14, -5)
    arc(on, 21, 43, 20, 6)
    return frame(on, "DONE", s)


def blocked(s, t):
    """The robot cannot go on: it needs another way, or your help."""
    on, color = {}, RED if t % 1.2 < 0.8 else grey(120)
    for c, way in ((LEFT, 1), (RIGHT, -1)):
        for k in range(-5, 6):
            for d in range(3):
                on[(round(c + k), round(EYE_Y + way * k * 0.5 + d - 1))] = color
    bar(on, 25, 38, 24, 25)
    return frame(on, "BLOCKED", s, RED)


# ---- faces for fun ----
def smile(s, t):
    on = {}
    if t % 5 > 4:  # wink once every five seconds
        ellipse(on, LEFT, EYE_Y, 5.2, 7.2)
        arc(on, 40, 52, 14, -3.4)
    else:
        eyes(on, 0, t)
    arc(on, 20, 44, 21, 6)
    cheeks(on)
    return frame(on, "HI!", s)


def hello(s, t):
    on, shape = {}, ["0110110", "1111111", "1111111", "1111111", "0111110", "0011100", "0001000"]
    n = round(11 * (1 + 0.14 * abs(math.sin(t * 4.2))))
    for c in (LEFT, RIGHT):
        for j in range(n):
            for i in range(n):
                if shape[min(6, j * 7 // n)][min(6, i * 7 // n)] == "1":
                    on[(round(c - n / 2 + i + 0.01), round(EYE_Y - n / 2 + j + 0.01))] = RED
    arc(on, 20, 44, 21, 6)
    return frame(on, "HELLO!", s)


def oops(s, t):
    on = {}
    for c in (LEFT, RIGHT):
        ellipse(on, c, EYE_Y, 7.4, 7.6, ring=2)
        ellipse(on, c, EYE_Y, 1.6, 1.6)
    ellipse(on, 31.5, 25, 3.4, 3.6, ring=1.5)
    return frame(on, "OOPS!", s)


def thinking(s, t):
    on = {}
    for c in (LEFT, RIGHT):
        ellipse(on, c + 4, EYE_Y - 2, 5.2, 6)
    for k in range(int(t * 4) % 4):
        for a in (0, 1):
            on[(24 + 7 * k + a, 24)] = on[(24 + 7 * k + a, 25)] = WHITE
    return frame(on, "HMM...", s)


def dizzy(s, t):
    on = {}
    for c, way in ((LEFT, 1), (RIGHT, -1)):
        for i in range(150):
            a = i / 150 * 2.35 * 2 * math.pi
            r = 0.6 + a * 0.47
            on[
                (round(c + r * math.cos(a + way * t * 3.8)), round(EYE_Y + r * math.sin(a + way * t * 3.8)))
            ] = WHITE
    for x in range(22, 43):
        y = 24 + round(1.4 * math.sin((x - 22) * 0.9))
        on[(x, y)] = on[(x, y + 1)] = WHITE
    return frame(on, "WHEEE!", s)


def sleepy(s, t):
    on = {}
    arc(on, LEFT - 6, LEFT + 6, 13, 3.4)
    arc(on, RIGHT - 6, RIGHT + 6, 13, 3.4)
    arc(on, 28, 35, 24, 1.4)
    write(on, "Z", 55, 6 - int(t * 1.6) % 2)
    if t * 0.8 % 1 < 0.5:
        for x, y in ((60, 1), (61, 1), (61, 2), (60, 3), (61, 3)):
            on[(x, y)] = WHITE
    return frame(on, "SLEEPY", s)


def stopped(s, t):
    on = {}
    for c in (LEFT, RIGHT):
        for k in range(-5, 6):
            for d in (0, 1):
                on[(round(c + k) + d, EYE_Y + k)] = on[(round(c - k) + d, EYE_Y + k)] = RED
    for x in range(24, 40):
        on[(x, 24)] = on[(x, 25)] = WHITE
    return frame(on, "STOPPED", s, RED)


# ---- useful screens ----
def lidar(s, t):
    """What the lidar sees now. One dot is s.meters_per_dot, and the front of the robot is up."""
    on, cx, cy = {}, 31.5, 17
    sweep = (t * 2.4) % (2 * math.pi)
    near = 99.0
    for angle, dist in s.scan:
        r = dist / s.meters_per_dot
        if abs((angle - sweep + math.pi) % (2 * math.pi) - math.pi) < 0.03:
            near = min(near, r)
        x, y = round(cx - r * math.sin(angle)), round(cy - r * math.cos(angle))
        if 0 <= x < W and 4 <= y < 30:
            age = ((sweep - angle) % (2 * math.pi)) / (2 * math.pi)
            level = int(255 - 125 * age)
            if on.get((x, y), (0,))[0] < level:
                on[(x, y)] = grey(level)
    for r in range(3, int(min(near, 45))):
        x, y = round(cx - r * math.sin(sweep)), round(cy - r * math.cos(sweep))
        if 0 <= x < W and 4 <= y < 30:
            on.setdefault((x, y), grey(95))
    for x, y in (
        (31, 15),
        (32, 15),
        (31, 16),
        (32, 16),
        (30, 18),
        (31, 17),
        (32, 17),
        (33, 18),
        (30, 19),
        (33, 19),
        (31, 18),
        (32, 18),
    ):
        on[(x, y)] = RED
    return frame(on, "LIDAR", s)


def arrow(s, t):
    on = {}
    if s.speed > 0.02:
        c, d = -s.vy / s.speed, s.vx / s.speed  # to the right and up on the screen
        for y in range(3, 30):
            for x in range(2, 32):
                px, py = x - 16.5, 16 - y
                u, v = px * c + py * d, abs(py * c - px * d)
                if (-11 <= u <= 2 and v <= 2.6) or (1 <= u <= 12 and v <= (12 - u) * 0.86):
                    on[(x, y)] = RED
    else:
        ellipse(on, 16.5, 16, 9, 9, RED, ring=2.4)
    write(on, "%.1f" % min(9.9, s.speed), 35, 6, font=BIG, size=2)
    write(on, "M/S", 49, 23)
    word = "PARKED" if s.speed <= 0.02 else "SLIDE" if abs(s.vy) > 2 * abs(s.vx) else "DRIVE"
    return frame(on, word, s)


def battery(s, t):
    on, v = {}, "%d%%" % round(s.battery)
    write(
        on,
        v,
        (W - text_width(v, BIG, 3)) // 2 if len(v) < 4 else 1,
        5,
        RED if s.battery <= 20 else WHITE,
        BIG,
        3 if len(v) < 4 else 2,
    )
    return frame(on, "BATTERY", s, RED if s.battery <= 20 else WHITE)


# ---- fun ----
CAT = [
    "#..............#..#.",
    "#..............####.",
    "#.............######",
    ".#............#.##.#",
    ".#............######",
    "..################..",
    "..###############...",
    "..###############...",
    "..###############...",
    "..##.##.....##.##...",
]


def cat(s, t):
    on, x0, rows = {}, 2 + round(2 * math.sin(t * 1.3)), list(CAT)
    rows.append("..#..#......#..#...." if int(t * 6) % 2 else "...#..#......#..#...")
    if int(t * 3) % 2:  # wag the tail
        rows[0], rows[1] = ".#" + rows[0][2:], "#." + rows[1][2:]
    for j, row in enumerate(rows):
        for i, bit in enumerate(row):
            if bit == "#":
                for a in (0, 1):
                    on[(x0 + 2 * i + a, 5 + 2 * j)] = on[(x0 + 2 * i + a, 6 + 2 * j)] = WHITE
    for x in range(W):
        if (x + int(t * 16)) % 5 < 2:
            on[(x, 28)] = grey(110)
    lx, ly = 54 + round(4 * math.sin(t * 3.1)), 21 + round(3 * math.sin(t * 4.7))
    for a in range(3):
        for b in range(3):
            on[(lx + a, ly + b)] = RED
    return frame(on, "MEOW", s)


def _snake_path():
    x, y, path = 8, 9, []
    for n, dx, dy in (
        (40, 1, 0),
        (8, 0, 1),
        (26, -1, 0),
        (4, 0, 1),
        (32, 1, 0),
        (4, 0, 1),
        (46, -1, 0),
        (16, 0, -1),
    ):
        for _ in range(n):
            path.append((x, y))
            x, y = x + dx, y + dy
    return path


SNAKE = _snake_path()


def snake(s, t):
    on, n = {}, int(t * 15)
    for x in range(1, 63):
        on[(x, 5)] = on[(x, 28)] = grey(110)
    for y in range(5, 29):
        on[(1, y)] = on[(62, y)] = grey(110)
    apple = SNAKE[((n // 40 + 1) * 40) % len(SNAKE)]
    for a in (0, 1):
        on[(apple[0] + a, apple[1])] = on[(apple[0] + a, apple[1] + 1)] = RED
    for k in range(24):
        x, y = SNAKE[(n - k) % len(SNAKE)]
        on[(x, y)] = on[(x, y + 1)] = on[(x + 1, y)] = on[(x + 1, y + 1)] = WHITE
    return frame(on, "SNAKE", s)


def joke(s, t):
    on = {}
    shown = int(t * 9) % 60  # types itself, then waits
    for r, line in enumerate(("I AM NOT", "A VACUUM", "CLEANER")):
        write(on, line[: max(0, shown - 8 * r)], 4, 3 + 10 * r, font=BIG)
    if shown >= 23:
        for x in (46, 47):
            on[(x, 28)] = on[(x, 29)] = RED
    write(on, s.name, W - 2 - text_width(s.name), 32)
    return on


STATUS = {
    f.__name__: f for f in (idle, ready, navigating, searching, detected, waiting, charging, done, blocked)
}
SCREENS = STATUS | {
    f.__name__: f
    for f in (lidar, arrow, battery, stopped, smile, hello, oops, thinking, dizzy, sleepy, cat, snake, joke)
}


class State:
    """What the screens can show. The ROS node keeps this up to date."""

    def __init__(self, name="WAKEBOT", battery=87.0, meters_per_dot=0.18):
        self.name, self.battery, self.meters_per_dot = name.upper(), battery, meters_per_dot
        self.vx = self.vy = self.wz = 0.0  # m/s forward, m/s left, rad/s to the left
        self.pan = self.tilt = 0.0  # rad, where the moving camera looks: left and up
        self.text = ""  # for "detected": the number of the box
        self.scan = []  # (angle to the left in rad, distance in m)

    @property
    def speed(self):
        return math.hypot(self.vx, self.vy)


def picture(name, state, t):
    """The screen as width * height * 3 bytes, for a sensor_msgs/Image with rgb8."""
    out = bytearray(W * H * 3)
    for (x, y), c in SCREENS[name](state, t).items():
        if 0 <= x < W and 0 <= y < H:
            i = 3 * (y * W + x)
            out[i : i + 3] = bytes(c)
    return bytes(out)
