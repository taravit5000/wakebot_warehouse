"""The missions: what to do, the clock, the bumps and your best time. No ROS in here, so it is easy to read, test and change.

A goal is one of these:
    A1, Z03, P1    a stop, a zone or a parking bay: drive there
    box            stop at a new stop and read the label of any box there with the camera
    sort           push a loose box into the field with its letter (testing area)
"""

import json
import math
import os

from .layout import ZONE_COLORS

STANDING = 0.05  # m/s: slower than this counts as standing still
BUMP_SECONDS = 5  # every bump adds this to your time
READ_DISTANCE = 1.3  # m: a label counts when the robot stands this close to the box
STOP_SIZE = 0.30  # m: how close to a stop mark


class Best:
    """Your best times, kept in a small file in your home folder."""

    def __init__(self, path="~/.wakebot/best.json"):
        self.path = os.path.expanduser(path)
        try:
            with open(self.path) as f:
                self.times = json.load(f)
        except (OSError, ValueError):
            self.times = {}

    def get(self, map_name, mission):
        return self.times.get(f"{map_name}/{mission}")

    def offer(self, map_name, mission, seconds):
        """Saves the time if it is a new best. Returns True if it is."""
        old = self.get(map_name, mission)
        if old is not None and old <= seconds:
            return False
        self.times[f"{map_name}/{mission}"] = round(seconds, 1)
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w") as f:
                json.dump(self.times, f, indent=1)
        except OSError:
            pass
        return True


def places_of(scene):
    """Every place that a mission can name: {name: (x, y, size x, size y)}"""
    p = {z["id"]: (z["x"], z["y"], *z["size"]) for z in scene["zones"]}
    p |= {k: (x, y, 2 * STOP_SIZE, 2 * STOP_SIZE) for k, (x, y, _) in scene["stops"].items()}
    parking = next((z for z in scene["zones"] if z["kind"] == "parking"), None)
    if parking:
        for i, dx in enumerate((-0.55, 0.55)):
            p[f"P{i + 1}"] = (parking["x"] + dx, parking["y"], 0.50, 0.55)
    return p


class Missions:
    def __init__(self, scene, best=None, free=False):
        self.scene, self.best, self.free = scene, best or Best(), free
        self.list = scene["missions"]
        self.boxes = {b["tag"]: b for b in scene["boxes"] if b["tag"]}
        self.loose = {b["id"].lower().replace("-", "_"): b for b in scene["boxes"] if b["place"] == "sort"}
        self.places = places_of(scene)
        for m in self.list:
            for g in m["goals"]:
                if g not in ("box", "sort") and g not in self.places:
                    raise ValueError(f"Mission '{m['name']}': there is no place called {g}")
        self.index, self.runs, self.events, self.pose, self.last = 0, 0, [], None, None
        self.restart()

    # ---- the current mission ----
    @property
    def mission(self):
        return self.list[self.index] if self.list else dict(name="Free drive", text="", goals=[])

    @property
    def goal(self):
        """The next place, or 'box', or None."""
        return (
            self.mission["goals"][self.done]
            if self.done < len(self.mission["goals"]) and not self.free
            else None
        )

    @property
    def best_time(self):
        return self.best.get(self.scene["name"], self.mission["name"])

    @property
    def result(self):
        return self.time + BUMP_SECONDS * self.bumps

    def restart(self, index=None):
        if index is not None and self.list:
            self.index = index % len(self.list)
        self.runs += 1  # a new number for every start
        self.state, self.done, self.time, self.bumps, self.distance = "ready", 0, 0.0, 0, 0.0
        self.begin = self.start = self.last = self.pose = None
        self.speed, self.still, self.touching, self.found, self.new_best = 0.0, 0.0, False, [], False
        self.stops = []  # where a box was found: every stop counts once per mission

    def say(self, text):
        self.events.append(text)

    def update(self, t, x, y, yaw, touching=(), labels=(), things={}):
        """Call this often, with the true position of the robot. touching: names of the solid things that it touches now.
        labels: the numbers of the box labels that a camera reads now. things: {name: (x, y)} of the loose boxes.
        """
        if self.last is None or t < self.last:
            self.last, self.pose = t, (x, y, yaw)
            self.begin = self.begin or (x, y)
            return
        dt = t - self.last
        if dt <= 0:
            return
        step = math.dist((x, y), self.pose[:2])
        if step > 3 * dt + 0.02:  # nobody drives 3 m/s: the robot was carried, for example back to the start
            step, self.begin = 0.0, (x, y)
        self.speed += (step / dt - self.speed) * min(1.0, dt / 0.15)
        self.last, self.pose = t, (x, y, yaw)
        self.still = self.still + dt if self.speed < STANDING else 0.0
        if self.free or not self.list:
            return
        if self.state == "ready" and math.dist((x, y), self.begin) > 0.03:
            self.state, self.start = "running", t
            self.say(f"Go! {self.mission['text']}")
        if self.state != "running":
            return
        self.time, self.distance = t - self.start, self.distance + step
        if touching and not self.touching:  # one crash is one bump, also when two things are touched
            self.bumps += 1
            self.say(f"Bump: {short(touching[0])}. +{BUMP_SECONDS} seconds")
        self.touching = bool(touching)
        total = len(self.mission["goals"])
        if self.goal == "sort":
            right = min(
                total, sum(self.in_field(b, *things[n]) for n, b in self.loose.items() if n in things)
            )
            if right > self.done:
                self.say(f"{right} of {total} boxes are in the right field")
            self.done = right
        elif self.reached(labels):
            self.done += 1
            if self.done < total:
                self.say(
                    f"{self.done} of {total}"
                    + (f": {self.boxes[self.found[-1]]['id']}" if self.found else "")
                )
        if self.done >= total:
            self.finish()

    def in_field(self, box, x, y):
        """Is the middle of the box inside the painted field of its group?"""
        fx, fy, w, h = self.scene["fields"][box["group"]]
        return abs(x - fx) < w / 2 - 0.05 and abs(y - fy) < h / 2 - 0.05

    def reached(self, labels):
        goal = self.goal
        x, y, _ = self.pose
        last = self.done == len(self.mission["goals"]) - 1
        if goal == "box":
            if self.speed > STANDING:
                return False
            for tag in labels:
                box = self.boxes.get(tag)
                if not box or not box["faces"]:  # only boxes on a shelf
                    continue
                face = min(box["faces"], key=lambda f: math.dist((x, y), (f["x"], f["y"])))
                if (
                    math.dist((x, y), (face["x"], face["y"])) < READ_DISTANCE
                    and face["stop"] not in self.stops
                ):
                    self.found.append(tag)
                    self.stops.append(face["stop"])
                    return True
            return False
        px, py, w, h = self.places[goal]
        inside = abs(x - px) <= w / 2 and abs(y - py) <= h / 2
        return inside and (not (last and self.mission.get("stand")) or self.still > 0.8)

    def finish(self):
        self.state = "done"
        self.new_best = self.best.offer(self.scene["name"], self.mission["name"], self.result)
        extra = f" ({self.time:.1f} + {self.bumps} x {BUMP_SECONDS} for bumps)" if self.bumps else ""
        self.say(f"Done in {self.result:.1f} seconds{extra}{'. New personal best!' if self.new_best else ''}")

    def report(self):
        m = self.mission
        return dict(
            map=self.scene["name"],
            run=self.runs,
            mission=self.index + 1,
            missions=len(self.list),
            name=m["name"],
            text=m["text"],
            state="free" if self.free else self.state,
            goal=self.goal,
            checkpoint=self.done,
            checkpoints=len(m["goals"]),
            time=round(self.time, 1),
            bumps=self.bumps,
            result=round(self.result, 1),
            best=self.best_time,
            new_best=self.new_best,
            distance=round(self.distance, 2),
            found=[self.boxes[t]["id"] for t in self.found],
            stops=self.stops,
        )

    # ---- for people ----
    def card(self):
        """What the window shows: the mission, what to do now, the sign to look for, and a few numbers."""
        r, m = self.report(), self.mission
        if r["state"] == "free":
            return dict(
                number="", name="Free drive", task="Go where you like.\nF brings the missions back.", rows=[]
            )
        goals, last, sign = m["goals"], self.done == len(m["goals"]) - 1, None
        kind = "Boxes" if "box" in goals or "sort" in goals else "Places"
        count = sum(g in ("box", "sort") for g in goals) or len(goals)
        if r["state"] == "ready":
            task = m["text"]
        elif r["state"] == "done":
            task = "Done, your best time so far!" if r["new_best"] else "Done."
            task += "\nR: again    N: next mission"
        elif self.goal == "box":
            task = "Stop at a new place and read a box label"
        elif self.goal == "sort":
            task = "Push every box into the field with its letter"
        else:
            task = "Drive to" if not (last and m.get("stand")) else "Drive to, then stand still"
            sign = self.sign_of(self.goal)
        rows = [
            ["Time", clock(r["result"] if r["state"] == "done" else r["time"])],
            ["Best", clock(r["best"])],
            [kind, f"{min(self.done, count)} of {count}"],
            ["Bumps", str(r["bumps"])],
        ]
        return dict(number=str(r["mission"]), name=m["name"], task=task, sign=sign, rows=rows)

    def sign_of(self, goal):
        """The sign at a place, as it hangs or lies in the warehouse: code, name, colour."""
        zone = next((z for z in self.scene["zones"] if z["id"] == goal), None)
        if zone:
            return dict(
                code=goal, name=zone["name"], color="#%02x%02x%02x" % tuple(ZONE_COLORS[zone["kind"]])
            )
        return dict(code=goal, name="", color="#eeefec" if goal.startswith("P") else "#dea62c")


def short(name):
    """warehouse::link::c_guard_00a > guard,  cart_1::link::c > cart"""
    parts = name.split("::")
    return (parts[-1][2:] if parts[0] == "warehouse" else parts[0]).split("_")[0]


def clock(seconds):
    return "-" if seconds is None else f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def load(path):
    with open(path) as f:
        return json.load(f)
