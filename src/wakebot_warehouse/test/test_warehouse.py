"""Checks the warehouses: every mission can be reached, nothing stands in the way, and the boxes are what they say they are."""

import csv
import math
import os
import random
import runpy
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import cv2
import numpy as np
import pytest
import yaml
from ament_index_python.packages import get_package_prefix, get_package_share_directory
from flat_world import CART, FlatWorld, corners, forgotten, lidar, program
from wakebot_screen.dots import State, text_width
from wakebot_screen.dots import picture as face
from wakebot_sound.contacts import Thing, gap
from wakebot_warehouse.board import picture
from wakebot_warehouse.missions import Best, Missions, load
from wakebot_warehouse.products import (
    FIELDS,
    SHELF_DEPTH,
    SHELF_HEIGHT,
    SIZES,
    at_point,
    grip_force,
    load_sizes,
)
from wakebot_warehouse.route import Route
from wakebot_warehouse.where import Plan, moved, points_of

HERE = os.path.join(get_package_share_directory("wakebot_warehouse"), "maps")
MAPS = sorted(f[:-5] for f in os.listdir(HERE) if f.endswith(".yaml"))  # also yours, if you add one


@pytest.fixture(params=MAPS)
def scene(request):
    return load(os.path.join(HERE, request.param, "scene.json"))


def game(scene, tmp_path, index=0):
    g = Missions(scene, Best(str(tmp_path / "best.json")))
    g.restart(index)
    g.update(0.0, 0, 0, 0)
    return g


def walk(g, points, speed=0.5):
    for x, y in points:
        x0, y0, _ = g.pose
        n = max(1, int(math.dist((x, y), (x0, y0)) / speed * 50))
        t = g.last
        for i in range(1, n + 1):
            g.update(t + i / 50, x0 + (x - x0) * i / n, y0 + (y - y0) * i / n, 0)


def stand(g, seconds=1.5, labels=()):
    t = g.last
    for i in range(1, int(seconds * 50) + 1):
        g.update(t + i / 50, *g.pose, labels=labels)


def open_route(scene):
    """The line, without the closed aisles."""
    route = Route(scene)
    for a in scene["closed"]:
        x, y, _ = scene["stops"][f"{a}1"]
        route.block((x, y - 0.3), 0.4)
    return route


def test_every_place_can_be_reached_without_touching_anything(scene):
    route, g = open_route(scene), Missions(scene)
    fixed = [
        Thing(f["name"], ("box", *f["size"][:2]), f["material"], f["x"], f["y"], f["yaw"], fixed=True)
        for f in scene["fixed"]
        if f["z"] < 0.2 and not f["name"].startswith("deck")
    ]
    robot = Thing("robot", ("round", 0.21), "steel")
    for name in {q for m in g.list for q in m["goals"]} - {"box", "sort"}:
        x, y = next((z["goal"][:2] for z in scene["zones"] if z["id"] == name), g.places[name][:2])
        way = route.way((0, 0), (x, y))
        assert way, name
        if name == next((z["id"] for z in scene["zones"] if z["kind"] == "inspection"), None):
            continue
        for p in way + [(x, y)]:
            robot.at(*p, 0)
            hit = min(fixed, key=lambda t: gap(robot, t))
            assert gap(robot, hit) > 0.08, f"{hit.name} is too close to the way to {name}"


def test_every_mission_can_be_finished(scene, tmp_path):
    route = open_route(scene)
    for index in range(len(scene["missions"])):
        g = game(scene, tmp_path, index)
        for _ in range(len(g.mission["goals"])):
            if g.goal == "sort":
                walk(g, [(0.5, 0)])
                places = {n: scene["fields"][b["group"]][:2] for n, b in g.loose.items()}
                first = dict(list(places.items())[:1])
                g.update(g.last + 0.02, *g.pose, things=first)
                assert g.done == 1 and g.state == "running"
                g.update(g.last + 0.02, *g.pose, things=places)
                break
            if g.goal == "box":
                b, f = next(
                    (b, f)
                    for b in scene["boxes"]
                    for f in b["faces"]
                    if b["tag"] and f["aisle"] not in scene["closed"] and f["stop"] not in g.stops
                )
                at = (scene["aisles"][f["aisle"]], f["y"])
                walk(g, route.way(g.pose[:2], at) + [at])
                stand(g, labels=[b["tag"]])
            else:
                at = next((z["goal"][:2] for z in scene["zones"] if z["id"] == g.goal), g.places[g.goal][:2])
                walk(g, route.way(g.pose[:2], at) + [at])
                stand(g)
        assert g.state == "done", g.mission["name"]


def test_one_box_counts_at_every_stop(tmp_path):
    scene = load(os.path.join(HERE, "hard", "scene.json"))
    g = game(scene, tmp_path, 2)
    box = scene["boxes"][0]
    stop = box["faces"][0]["stop"]
    same = [b["tag"] for b in scene["boxes"] if any(f["stop"] == stop for f in b["faces"])]
    assert len(same) > 1
    walk(g, Route(scene).way((0, 0), scene["stops"][stop][:2]) + [scene["stops"][stop][:2]])
    stand(g, labels=same)
    stand(g, labels=same)
    assert g.done == 1 and g.stops == [stop]


def test_clock_bumps_and_best_time(tmp_path):
    scene = load(os.path.join(HERE, "easy", "scene.json"))
    g = game(scene, tmp_path)
    stand(g, 2)
    assert g.state == "ready" and g.time == 0
    walk(g, [(1, 0)])
    assert g.state == "running"
    rack, guard = "warehouse::link::c_rack_00_0", "warehouse::link::c_guard_00a"
    g.update(g.last + 0.02, 1.01, 0, 0, touching=[rack])
    g.update(g.last + 0.02, 1.02, 0, 0, touching=[rack, guard])  # the same crash
    assert g.bumps == 1 and any("Bump: rack" in e for e in g.events)
    goal = scene["zones"][0]["goal"]
    walk(g, [(goal[0], 0), goal[:2]])
    assert g.state == "done" and g.new_best and g.result == g.time + 5
    slow = game(scene, tmp_path)
    slow.update(0.5, 0.1, 0, 0)
    slow.update(60.0, 0.1, 0.0, 0)
    walk(slow, [(goal[0], 0), goal[:2]])
    assert slow.state == "done" and not slow.new_best and slow.best_time < 60


def test_a_robot_that_is_carried_does_not_start_the_clock(tmp_path):
    scene = load(os.path.join(HERE, "easy", "scene.json"))
    g = game(scene, tmp_path)
    walk(g, [(1, 0)])
    runs = g.report()["run"]
    g.restart(1)
    g.update(g.last or 100.0, 1.0, 0, 0)  # an old message, from before somebody put the robot back
    g.update(g.last + 0.02, 0.0, 0, 0)
    stand(g, 1)
    assert g.state == "ready" and g.time == 0 and g.report()["run"] == runs + 1
    walk(g, [(1, 0)])
    assert g.state == "running"


def test_wrong_place_name_gives_a_clear_message(scene):
    scene["missions"] = [dict(name="x", text="", goals=["Z99"])]
    with pytest.raises(ValueError, match="no place called Z99"):
        Missions(scene)


def test_labels_are_unique(scene):
    tags = [b["tag"] for b in scene["boxes"] if b["tag"]]
    assert len(set(tags)) == len(tags) and max(tags) < 587
    assert len({b["id"] for b in scene["boxes"]}) == len(scene["boxes"])


def test_boxes_follow_the_grid_of_real_transport_boxes():
    """2 S cover 1 M, 2 M cover 1 L, 4 L cover a Euro pallet, and all fit on a shelf."""
    area = {k: v[0] * v[1] for k, v in SIZES.items()}
    assert math.isclose(2 * area["S"], area["M"]) and math.isclose(2 * area["M"], area["L"])
    assert math.isclose(4 * area["L"], 1.2 * 0.8)
    assert all(v[1] <= SHELF_DEPTH and v[2] <= SHELF_HEIGHT for v in SIZES.values())
    assert math.isclose(
        grip_force("M", friction=0.5, safety=1.0), 2 * 9.81
    )  # 2 fingers, mu 0.5: each presses with m g


def test_wrong_box_sizes_give_a_clear_message(tmp_path):
    f = tmp_path / "boxes.yaml"
    f.write_text("X: {length: 300, width: 200, height: 900, mass: 1}")
    with pytest.raises(ValueError, match="Box X does not fit on a shelf"):
        load_sizes(str(f))


def test_boxes_stand_next_to_each_other_not_in_each_other(scene):
    shelves = {}
    for b in scene["boxes"]:
        if b["place"] == "shelf":
            x, y, z, yaw = b["at"]
            length, width, _, _ = SIZES[b["size"]]
            along = abs(math.sin(yaw)) * length + abs(math.cos(yaw)) * width
            shelves.setdefault((x, z), []).append((y - along / 2, y + along / 2))
    for q in shelves.values():
        q.sort()
        assert all(a[1] < b[0] + 0.002 for a, b in zip(q, q[1:]))


def test_the_product_list_says_the_same_as_the_warehouse(scene):
    with open(os.path.join(HERE, scene["name"], "products.csv")) as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == FIELDS and len(rows) == len(scene["boxes"])
    moving = {m["name"]: m for m in scene["moving"]}
    for r, b in zip(rows, scene["boxes"]):
        length, width, height, mass = SIZES[b["size"]]
        assert (r["id"], int(r["tag"]), float(r["mass_kg"])) == (b["id"], b["tag"], mass)
        assert (int(r["length_mm"]), int(r["height_mm"])) == (round(length * 1000), round(height * 1000))
        if r["movable"] == "yes":
            assert (
                moving[r["model"]]["shape"] == ["box", length, width, height]
                and moving[r["model"]]["mass"] == mass
            )


def test_a_click_finds_the_right_box(scene):
    boxes = scene["boxes"]
    for b in boxes[:: max(1, len(boxes) // 20)]:
        x, y, z, _ = b["at"]
        assert at_point(boxes, {}, x, y, z + SIZES[b["size"]][2])["id"] == b["id"]  # the middle of the top
    assert at_point(boxes, {}, 0, 0, 0) is None


def test_bumps_are_measured_at_shapes_that_exist(scene):
    root = ET.parse(os.path.join(HERE, scene["name"], "world_low.sdf")).getroot()
    link = root.find(".//model[@name='warehouse']/link")
    shapes = {c.get("name") for c in link.findall("collision")}
    watched = {c.text for c in link.findall("sensor[@type='contact']/contact/collision")}
    assert watched <= shapes and len(watched) > 20 and not watched & {"c_floor", "c_ramp", "c_deck"}
    assert len(root.findall(".//sensor[@type='contact']")) == 1 + len(scene["carts"])


@pytest.mark.parametrize("preset", ["low", "balanced", "high"])
def test_gazebo_can_read_every_file(scene, preset):
    folder = os.path.join(HERE, scene["name"])
    root = ET.parse(os.path.join(folder, f"world_{preset}.sdf")).getroot()
    files = {e.text for e in root.iter() if e.text and e.text.startswith(("meshes/", "pictures/"))}
    assert len(files) > 30 and all(os.path.isfile(os.path.join(folder, f)) for f in files)
    if shutil.which("gz"):
        out = subprocess.run(
            ["gz", "sdf", "-k", f"world_{preset}.sdf"], cwd=folder, capture_output=True, text=True
        )
        assert "Valid" in out.stdout, out.stdout + out.stderr


def test_the_robot_finds_its_place_with_the_lidar(scene):
    """A pretend lidar in the floor plan: the search must find the place where it stood."""
    plan, r = Plan(scene), np.random.default_rng(3)
    way = np.linspace(0, 2 * math.pi, 180, endpoint=False)
    places = [scene["start"]] + [
        list(plan.places[i]) + [r.uniform(-3, 3)] for i in r.integers(0, len(plan.places), 6)
    ]
    good = 0
    for x, y, a in places:
        far = np.arange(0.15, 12, 0.02)
        P = np.stack([np.cos(way), np.sin(way)], 1)[:, None] * far[:, None]
        d = plan.look(plan.far, moved((x, y, a), P.reshape(-1, 2)), 0.0).reshape(len(way), -1)
        hit = (d < 0.02).argmax(1)
        seen = (d < 0.02).any(1)
        points = P[np.arange(len(way)), hit][seen]
        pose, fits, second = plan.find(points, [x, y, a] if second_looks_the_same(scene) else None)
        good += math.dist(pose[:2], (x, y)) < 0.08 and math.cos(pose[2] - a) > 0.99
    assert good >= len(places) - 1


def second_looks_the_same(scene):
    """In the hard warehouse all aisles look the same: there the robot needs a hint."""
    return len(scene["aisles"]) > 4


@pytest.mark.parametrize(
    "settings",
    [
        dict(missing_labels=20, dirty_labels=10),
        dict(arrangement="randomized", seed=9),
        dict(movable_stops=["A1"]),
    ],
)
def test_your_own_settings_work(tmp_path, settings):
    from wakebot_warehouse.sdf import build

    with open(os.path.join(HERE, "easy.yaml")) as f:
        base = yaml.safe_load(f)
    world = build(base | settings, str(tmp_path / "mine"))
    scene = load(str(tmp_path / "mine" / "scene.json"))
    if "missing_labels" in settings:
        assert sum(b["tag"] == 0 for b in scene["boxes"]) == 20
        read = cv2.imread(str(tmp_path / "mine" / "pictures" / "labels.png"), 0)
        find = program("label_reader").finder(read.shape[1] * 2)
        found = set(find(cv2.resize(read, None, fx=2, fy=2))[1].ravel().tolist())
        clean = {b["tag"] for b in scene["boxes"] if b["tag"] and not b.get("dirty")}
        dirty = {b["tag"] for b in scene["boxes"] if b.get("dirty")}
        assert clean <= found and len(dirty) == 10 and not dirty & found
    if "movable_stops" in settings:  # real boxes on real shelves
        loose = [m for m in world.moving if m["look"] == "box" and m["z"] > 0.1]
        assert len(loose) > 10 and any("shelf" in f["name"] for f in scene["fixed"])


@pytest.mark.parametrize("name", ["nav2", "slam"])
def test_settings_have_no_yaml_shortcuts(name):
    """ROS 2 cannot read '&name' and '*name' in a settings file."""
    with open(os.path.join(HERE, "..", "config", name + ".yaml")) as f:
        assert not any(t in line for line in f for t in (": &", ": *"))


def test_the_robot_gets_around_boxes_on_the_line():
    """6 tours in a flat world, each with two small boxes at random places. No bump, and nobody gets stuck."""
    world, r = FlatWorld("easy"), random.Random(7)
    for i in range(6):
        boxes = forgotten(world.scene, r, sizes="S")
        assert world.run(boxes, seed=i)[0] == "ok", boxes


@pytest.mark.parametrize("tour", [14, 18, 47])
def test_the_robot_and_the_carts_do_not_block_each_other(tour):
    """In these tours the first version stood next to a cart forever."""
    assert FlatWorld("medium").run(seed=tour, carts=True)[0] == "ok"


def test_a_cart_and_a_barrier_do_not_make_the_robot_lost():
    """The lidar sees many things that are not in the floor plan. That is not the same as standing at a wrong place."""
    world, rng, here = FlatWorld("medium"), np.random.default_rng(1), (7.95, 1.85, math.pi / 2)
    plan, limit = Plan(world.scene), world.robot_program.LOST
    for x in (7.0, 7.5, 7.95, 8.4, 9.0):
        m = lidar(world.fixed + [corners(x, 0.42, *CART, 0)], here, rng)
        P = points_of(m.ranges, m.angle_min, m.angle_increment)
        assert plan.match(here, P) > limit + 0.05
        for wrong in ((1, 0, 0), (9.95, 3, math.pi / 2), (15, 0, 1)):
            assert plan.match(wrong, P) < limit


def test_the_wall_screen_and_the_notes_can_show_every_goal(scene, tmp_path):
    """The goal "sort" once stopped the whole referee, because the screen has no small letters."""
    g = game(scene, tmp_path)
    for i, mission in enumerate(scene["missions"]):
        g.restart(i)
        for g.state in ("ready", "running", "done"):
            for g.done in range(len(mission["goals"]) + (g.state == "done")):
                assert picture(g.report()).any()
                assert len(g.card()["rows"]) == 4
    g.free = True
    assert picture(g.report()).any() and g.card()["rows"] == []


def test_the_face_can_show_any_text():
    """Programs of other people send what they like."""
    assert text_width("hello ä€ 你好!") > 0
    state = State()
    state.text = "box number 7, ä"
    assert face("detected", state, 1.0)


def test_the_window_shows_the_robot_first(scene):
    """The free camera starts inside the hall and looks at the robot."""
    x, y, z, pitch, yaw = scene["view"]
    rx, ry, _ = scene["start"]
    west, south, east, north = scene["bounds"]
    assert west < x < east and south < y < north and 1 < z < 3
    assert abs(math.atan2(ry - y, rx - x) - yaw) < 0.45  # m and rad: it is in the picture
    assert abs(math.atan2(z, math.dist((x, y), (rx, ry))) - pitch) < 0.35


OURS = f"{get_package_prefix('wakebot_description')}/lib/wakebot_description"


def test_an_old_warehouse_closes_before_a_new_one_starts():
    """Two at once mix up. But one in another partition is not our business."""
    old = lambda name: subprocess.Popen(
        ["bash", "-c", "exec -a 'gz sim -s wakebot' sleep 60"], env=os.environ | {"GZ_PARTITION": name}
    )
    same, other = old("test_a"), old("test_b")
    try:
        ask = [sys.executable, f"{OURS}/close_old"]
        env = os.environ | {"GZ_PARTITION": "test_a"}
        while b"sleep" not in open(f"/proc/{same.pid}/comm", "rb").read():
            pass
        first, second = (subprocess.run(ask, env=env, capture_output=True, text=True).stdout for _ in "12")
        assert "closed now" in first and same.wait(5) == -9
        assert second == "" and other.poll() is None
    finally:
        same.kill()
        other.kill()


@pytest.mark.parametrize(
    "driver, yours, usual, answer",
    [
        (True, {}, "Mesa Intel", "RTX"),  # two cards: take the big one
        (False, {}, "Mesa Intel", "Mesa Intel"),  # only one card
        (True, {"DRI_PRIME": "0"}, "Mesa Intel", "Mesa Intel"),  # you chose yourself
        (True, {}, "RTX", "RTX"),  # it is already the big one
    ],
)
def test_a_laptop_with_two_graphics_cards_uses_the_big_one(monkeypatch, driver, yours, usual, answer):
    program = runpy.run_path(f"{OURS}/graphics_card")
    choose = program["choose"]
    for k in ("LIBGL_ALWAYS_SOFTWARE", "DRI_PRIME", "__NV_PRIME_RENDER_OFFLOAD", "__GLX_VENDOR_LIBRARY_NAME"):
        monkeypatch.delenv(k, raising=False)
    for k, v in yours.items():
        monkeypatch.setenv(k, v)
    maker = {"RTX": "NVIDIA Corporation"}
    choose.__globals__["card"] = lambda: [maker.get(usual, "Intel"), usual]
    choose.__globals__["os"] = type("os", (), dict(environ=os.environ, path=type("p", (), dict(exists=lambda f: driver))))
    again = type("done", (), dict(stdout="RTX (NVIDIA Corporation)\n"))
    choose.__globals__["subprocess"] = type("sub", (), dict(run=lambda *a, **k: again))
    name, settings = choose()
    assert name.startswith(answer)
    assert bool(settings) == (answer != usual)
    assert program["small"](name) == ("Intel" in name)


def test_the_normal_start_is_only_the_warehouse(scene):
    """The normal Gazebo window: no notes, and no keys that drive the robot."""
    folder = f"{get_package_share_directory('wakebot_warehouse')}/maps/{scene['name']}"
    for preset in ("low", "balanced", "high"):
        text = open(f"{folder}/window_{preset}.config").read()
        parts = [p.get("filename") for p in ET.fromstring("<all>" + text.split("?>")[1] + "</all>").iter("plugin")]
        assert {"MinimalScene", "InteractiveViewControl", "WorldControl", "WorldStats", "EntityTree"} <= set(parts)
        assert "<quiet>true</quiet>" in text
        assert "<quiet>" not in open(f"{folder}/game_{preset}.config").read()


def test_the_wheels_never_have_to_turn_faster_than_their_motors():
    """Too much at once makes the robot slower, but it keeps its direction."""
    program = runpy.run_path(f"{OURS}/drive")
    drive, twist = program["Drive"].__new__(program["Drive"]), type("v", (), {})
    drive.limit, drive.want, drive.when, drive.wait = [2.1, 1.8, 3.0], {}, {"code": -9.0}, {"code": 0.7}
    drive.seconds = lambda: 0.0
    for x, y, turn in ((0.5, 0.2, 0.3), (2.1, 0, 0), (2.1, 1.8, 0), (9, 9, 9), (-2.1, 0.5, 2)):
        twist.linear = type("v", (), dict(x=float(x), y=float(y)))
        twist.angular = type("v", (), dict(z=float(turn)))
        drive.command("code", twist)
        a, b, c = drive.want["code"]
        assert (abs(a) + abs(b) + 0.23 * abs(c)) / 0.04 < 52.6
        x, y = max(-2.1, min(2.1, x)), max(-1.8, min(1.8, y))
        assert a * y == pytest.approx(b * x)
    drive.command("code", type("m", (), dict(twist=type("t", (), dict(linear=type("v", (), dict(x=0.5, y=0.1)), angular=type("v", (), dict(z=0.0)))))))
    assert drive.want["code"] == [0.5, 0.1, 0.0]


def test_the_cameras_see_the_farthest_wall(scene):
    """Gazebo paints everything behind the range of a camera grey, so colour must reach across the whole hall."""
    robot = ET.parse(f"{get_package_share_directory('wakebot_description')}/urdf/sim.xacro").getroot()
    cameras = [s.find("camera") for s in robot.iter("sensor") if "camera" in s.get("type")]
    assert len(cameras) == 2
    west, south, east, north = scene["bounds"]
    for camera in cameras:
        assert float(camera.find("clip/far").text) > math.hypot(east - west, north - south) + 1
    assert float(cameras[0].find("depth_camera/clip/far").text) == 10  # as a real depth camera
