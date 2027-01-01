"""The picture for the dot screen on the wall: 64 x 37 dots with the mission, the clock, the checkpoints and the bumps."""

import numpy as np
from wakebot_screen.dots import BIG, RED, WHITE, H, W, text_width, write

FONT = BIG | {
    ":": "0 0 1 0 1 0 0",
    "/": "00001 00001 00010 00100 01000 10000 10000",
    "-": "000 000 000 111 000 000 000",
}
GREY = (150, 150, 150)


def clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def picture(r):
    """r: the report of the missions."""
    on = {}
    if r["state"] == "free":
        write(on, "FREE DRIVE", 2, 4, WHITE)
        write(on, "GO WHERE", 2, 15, GREY)
        write(on, "YOU LIKE", 2, 24, GREY)
    else:
        title = {
            "ready": f"MISSION {r['mission']}",
            "running": f"MISSION {r['mission']}",
            "done": "NEW BEST!" if r["new_best"] else "DONE!",
        }[r["state"]]
        write(on, title, 2, 2, WHITE)
        goal = (r["goal"] or "").upper()  # Z01, A2, BOX or SORT
        write(on, goal, W - 2 - text_width(goal), 2, GREY)
        value = clock(r["result"] if r["state"] == "done" else r["time"])
        write(on, value, (W - text_width(value, FONT, 2)) // 2, 10, WHITE, FONT, 2)
        total = min(r["checkpoints"], 10)
        for i in range(total):  # one block for each checkpoint
            full = i < r["checkpoint"]
            for x in range(4):
                for y in range(4):
                    if full or x in (0, 3) or y in (0, 3):
                        on[(2 + i * 6 + x, 28 + y)] = WHITE if full else GREY
        if r["bumps"]:
            text = str(r["bumps"])
            write(on, text, W - 2 - text_width(text), 28, RED)
    im = np.zeros((H, W, 3), "u1")
    for (x, y), c in on.items():
        if 0 <= x < W and 0 <= y < H:
            im[y, x] = c
    return im
