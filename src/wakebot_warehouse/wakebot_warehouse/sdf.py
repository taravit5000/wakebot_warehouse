"""Writes a World as files: world_low/balanced/high.sdf for Gazebo, scene.json for the missions, map.pgm + map.yaml for Nav2."""

import json
import math
import os
import shutil

import numpy as np

from . import looks, products, signs
from . import world as w
from .layout import SORT_FIELD
from .shade import Shade
from .shapes import Shapes

PRESETS = ("low", "balanced", "high")
LIDAR_HEIGHT = 0.166


WINDOW = """<?xml version="1.0"?>
<window><width>1280</width><height>800</height><dialog_on_exit>false</dialog_on_exit>
  <style material_theme="Light" material_primary="#F6F6F2" material_accent="#1C2026"
    toolbar_color_light="#F6F6F2" toolbar_text_color_light="#1C2026"
    plugin_toolbar_color_light="#E4E4DF" plugin_toolbar_text_color_light="#1C2026"/>
  <menus><drawer default="false"/></menus>
</window>"""
NORMAL_WINDOW = """<?xml version="1.0"?>
<window><width>1280</width><height>800</height><dialog_on_exit>false</dialog_on_exit>
  <menus><drawer default="false"/></menus>
</window>"""


def visual(material, file, preset, lift=0.0, prefix="", moves=False, lit=False):
    """One mesh with its material. Only things that move throw a shadow: the shade of everything else is painted (shade.py).
    LOW graphics leaves out reflections and fine surfaces."""
    color, rough, metal, picture, opt = looks.look(material)
    c, clear, fine = " ".join(map(str, color)), opt.get("clear", 1), preset != "low"
    lit = lit and picture
    gloss = opt.get("gloss") if fine else None
    maps = "".join(
        f"<{kind}>pictures/{file_}</{kind}>"
        for kind, file_ in (
            ("albedo_map", picture),
            ("normal_map", opt.get("normal") if fine else None),
            ("roughness_map", gloss),
            ("emissive_map", picture if lit else None),
            ("environment_map", "room.dds" if fine and rough < 0.7 and not opt.get("glow") else None),
        )
        if file_
    )
    return "".join(
        [
            f'<visual name="v_{prefix}{file[:-4]}">',
            f"<pose>0 0 {lift:.4f} 0 0 0</pose>" if lift else "",
            "" if moves and clear == 1 else "<cast_shadows>false</cast_shadows>",
            f"<transparency>{1 - clear:.2f}</transparency>" if clear < 1 else "",
            f"<geometry><mesh><uri>meshes/{file}</uri></mesh></geometry><material><ambient>{c} {clear}</ambient><diffuse>{c} {clear}</diffuse><specular>0.2 0.2 0.2 1</specular>",
            (
                f"<emissive>{c} 1</emissive>"
                if opt.get("glow")
                else "<emissive>0.45 0.45 0.45 1</emissive>" if lit else ""
            ),
            f"<pbr><metal><metalness>{metal}</metalness><roughness>{1 if gloss else rough if fine else max(rough, 0.4)}</roughness>{maps}</metal></pbr></material></visual>",
        ]
    )


def bumper(name, collisions):
    """A contact sensor: it tells who touches these shapes, on the Gazebo topic /warehouse/bumps."""
    shapes = "".join(f"<collision>{c}</collision>" for c in collisions)
    return (
        f'<sensor name="{name}" type="contact"><always_on>true</always_on><update_rate>50</update_rate>'
        f"<contact>{shapes}<topic>/warehouse/bumps</topic></contact></sensor>"
    )


def inertia(shape, m):
    a = shape[1:]
    if shape[0] == "ball":
        return [2 / 3 * m * a[0] ** 2] * 3
    if shape[0] == "round":
        return [m * (3 * a[0] ** 2 + a[1] ** 2) / 12] * 2 + [m * a[0] ** 2 * 0.75]
    return [
        m * (a[1] ** 2 + a[2] ** 2) / 12,
        m * (a[0] ** 2 + a[2] ** 2) / 12,
        m * (a[0] ** 2 + a[1] ** 2) / 12,
    ]


def model(m, shapes, preset):
    """One loose thing as a Gazebo model. m: its numbers (see World.moving). shapes: [(material, mesh file)]"""
    kind, a, mass, end = m["shape"][0], m["shape"][1:], m["mass"], ""
    if m["look"] == "ball":
        geo, half, kind = f"<sphere><radius>{a[0]}</radius></sphere>", a[0], "ball"
        # a rolling ball loses a little energy, as on real concrete
        end = '<plugin filename="gz-sim-hydrodynamics-system" name="gz::sim::systems::Hydrodynamics"><link_name>link</link_name><water_density>0</water_density><xU>-0.03</xU><yV>-0.03</yV><kP>-0.0012</kP><mQ>-0.0012</mQ><nR>-0.0012</nR></plugin>'
    elif kind == "round":
        geo, half = f"<cylinder><radius>{a[0]}</radius><length>{a[1]}</length></cylinder>", a[1] / 2
    else:
        geo, half = f"<box><size>{a[0]} {a[1]} {a[2]}</size></box>", a[2] / 2
    i = inertia([kind, *a], mass)
    visuals = "\n        ".join(visual(k, f, preset, -half, moves=True) for k, f in shapes)
    return f"""<model name="{m["name"]}"><pose>{m["x"]} {m["y"]} {m["z"] + half + 0.002:.4f} 0 0 {m["yaw"]:.4f}</pose><link name="link">
        <inertial><mass>{mass}</mass><inertia><ixx>{i[0]:.6f}</ixx><iyy>{i[1]:.6f}</iyy><izz>{i[2]:.6f}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
        <collision name="c"><geometry>{geo}</geometry><surface><friction><ode><mu>{m["grip"]}</mu><mu2>{m["grip"]}</mu2></ode></friction></surface></collision>
        {visuals}
      </link>{end}</model>"""


def new_box(folder, size, name, x, y, z=0.0, yaw=0.0, preset="balanced"):
    """A box without a label for a warehouse that is already open, as SDF text. folder: the folder of the map."""
    length, width, height, mass = products.SIZES[size]
    start = f"box_{size}_"
    files = sorted(f for f in os.listdir(f"{folder}/meshes") if f.startswith(start))
    m = dict(name=name, look="box", x=x, y=y, z=z, yaw=yaw, mass=mass, grip=products.FRICTION)
    text = model(
        m | dict(shape=["box", length, width, height]), [(f[len(start) : -4], f) for f in files], preset
    )
    for part in ("meshes/", "pictures/"):
        text = text.replace(f">{part}", f">file://{folder}/{part}")
    return f'<sdf version="1.10">{text}</sdf>'


class Writer:
    def __init__(self, world, folder):
        self.w, self.folder = world, folder
        self.lay = world.layout

    def write(self):
        world, out = self.w, self.folder
        for name in ("meshes", "pictures"):
            shutil.rmtree(f"{out}/{name}", ignore_errors=True)
            os.makedirs(f"{out}/{name}")
        lay = self.lay
        self.shade = Shade(
            (lay.x0, lay.y0, lay.x1, lay.y1), world.main.blocks, world.lamps, w.WALL - 0.4, world.night
        )
        looks.write(world, f"{out}/pictures", self.shade)
        at = self.labels()
        styles = looks.styles()
        self.main = world.main.write(f"{out}/meshes", "", styles, self.shade)
        self.decor = world.decor.write(f"{out}/meshes", "decor_", styles, self.shade)
        for size, shape in products.SIZES.items():  # every size, also for boxes that you add later
            g = Shapes(seed=3)
            world.carton(g, 0, 0, 0, shape)
            g.write(f"{out}/meshes", f"box_{size}_", styles)
        self.looks = {m["name"]: self.loose(m, at) for m in world.moving}
        g = Shapes()
        g.sign(0, 0, 0, 2.4, 2.4 * 37 / 64, "board", (0, -1, 0))
        g.write(f"{out}/meshes")
        for preset in PRESETS:
            with open(f"{out}/world_{preset}.sdf", "w") as f:
                f.write(self.sdf(preset))
            with open(f"{out}/window_{preset}.config", "w") as f:  # the normal window of Gazebo
                f.write(f"{NORMAL_WINDOW}\n{self.normal_window}\n")
            with open(f"{out}/game_{preset}.config", "w") as f:  # with our printed notes
                f.write(f"{WINDOW}\n{self.window}\n")
        with open(f"{out}/scene.json", "w") as f:
            json.dump(self.scene(), f, indent=1)
        products.write_list(f"{out}/products.csv", world.boxes, world.moving)
        self.nav_map()
        return self

    def labels(self):
        """One big picture with all labels, and the place of every label in it."""
        shapes, light = self.w.main, {}
        names = [n for n in shapes.parts if n.startswith("label") and n[5:].isdigit()]
        for name in names:
            faces = shapes.parts[name]
            light[int(name[5:])] = float(
                self.shade([np.mean(f[0], 0) for f in faces], [f[2][0] for f in faces]).mean()
            )
        at = signs.labels(f"{self.folder}/pictures/labels.png", self.w.boxes, products.SIZES, light)
        faces = []
        for name in names:
            q = at[int(name[5:])]
            faces += [
                (P, [(q[0] + u * (q[2] - q[0]), q[1] + v * (q[3] - q[1])) for u, v in U], N)
                for P, U, N in shapes.parts.pop(name)
            ]
        if faces:
            shapes.parts["labels"] = faces
        return at

    def loose(self, m, at):
        """The shape of one movable thing. Products of one size share their mesh; only the label is different."""
        g, a, world = Shapes(seed=3), m["shape"][1:], self.w
        name, styles = m["look"], looks.styles()
        if m["look"] == "box":  # a label on every side, so it can be read from everywhere
            world.carton(g, 0, 0, 0, a)
            lab, q, z = Shapes(), at.get(m["tag"]), a[2] * 0.52
            if q and m["tag"]:
                for e in (-1, 1):
                    lab.sign(e * (a[0] / 2 + 0.002), 0, z, *w.LABEL, "labels", (e, 0, 0), uv=q)
                    lab.sign(0, e * (a[1] / 2 + 0.002), z, *w.LABEL, "labels", (0, e, 0), uv=q)
            files = g.write(f"{self.folder}/meshes", f"box_{m['size']}_", styles)
            return list(files.items()) + list(lab.write(f"{self.folder}/meshes", m["name"] + "_").items())
        if m["look"] == "tote":
            world.tote(g, 0, 0, 0, 0, "tote_blue")
        if m["look"] == "ball":
            g.ball(0, 0, 0, a[0], "ball")
        if m["look"] == "drum":
            r, h, b = a[0], a[1], 0.006
            g.round(
                0,
                0,
                0,
                [
                    (r - b, 0),
                    (r, b),
                    (r, 0.11),
                    (r + 0.005, 0.118),
                    (r, 0.126),
                    (r, 0.23),
                    (r + 0.005, 0.238),
                    (r, 0.246),
                    (r, h - b),
                    (r - b, h),
                    (r - 0.014, h),
                    (r - 0.014, h - 0.012),
                ],
                "drum",
                36,
                False,
            )
            g.round(0, 0, h - 0.0125, [(r - 0.013, 0), (r - 0.013, 0.0005)], "steel", 36)
            g.round(0.06, 0, h - 0.012, [(0.022, 0), (0.022, 0.012)], "steel", 16)
        return list(g.write(f"{self.folder}/meshes", name + "_", styles).items())

    # ---- files for other programs ----
    def scene(self):
        world, lay = self.w, self.lay
        keep = ("name", "x", "y", "z", "yaw", "shape", "mass", "material", "rolls")
        return dict(
            name=world.s["name"],
            title=world.s["title"],
            robot=dict(length=0.388, width=0.376),
            start=[0.0, 0.0, 0.0],
            bounds=[lay.x0, lay.y0, lay.x1, lay.y1],
            road_half=w.ROAD_HALF,
            zones=lay.zones,
            aisles=lay.aisle_x,
            stops={k: [round(x, 4), round(y, 4), round(math.pi / 2, 4)] for k, (x, y) in lay.stops.items()},
            lines=lay.lines,
            boxes=world.boxes,
            fields={k: [round(x, 3), round(y, 3), *SORT_FIELD] for k, (x, y) in lay.sort_fields.items()},
            fixed=world.fixed,
            moving=[{k: m[k] for k in keep} for m in world.moving],
            ground=world.ground,
            closed=world.s["closed_aisles"],
            carts=self.cart_routes(),
            missions=world.s["missions"],
            back_road=lay.back_road,
            view=[round(v, 3) for v in self.view()],
            cross_road=lay.cross_road,
        )

    def cart_routes(self):
        """Other traffic. Every cart drives between two points and stops when something is in front of it."""
        lay, n = self.lay, self.w.s["carts"]
        road = [
            [(lay.zone("receiving")["x"] + 1.2, 0.42), (lay.packing_x + 0.6, 0.42)],
            [(lay.packing_x + 1.0, -0.42), (6.0, -0.42)],
        ]
        back = [
            [(lay.rack_x[0] + 0.5, y), (lay.rack_x[-1] - 0.5, y)]
            for y in (lay.back_road, lay.cross_road)
            if y
        ]
        return [dict(name=f"cart_{i + 1}", points=p) for i, p in enumerate((road[:1] + back + road[1:])[:n])]

    def nav_map(self, cell=0.05):
        """What the lidar can see, as a map for Nav2. The ramp and the deck are marked as closed: the navigation stays on the floor."""
        lay = self.lay
        nx, ny = int(math.ceil((lay.x1 - lay.x0) / cell)), int(math.ceil((lay.y1 - lay.y0) / cell))
        gx, gy = np.meshgrid(lay.x0 + (np.arange(nx) + 0.5) * cell, lay.y0 + (np.arange(ny) + 0.5) * cell)
        grid = np.full((ny, nx), 254, "u1")
        things = [
            (f["x"], f["y"], f["yaw"], *f["size"][:2])
            for f in self.w.fixed
            if f["z"] < LIDAR_HEIGHT and f["z"] + f["size"][2] > 0.10
        ]
        if self.w.slope:
            s = self.w.slope
            things.append((s["x"], s["y"], 0, s["width"], s["length"]))
        for x, y, yaw, a, b in things:
            c, s = math.cos(yaw), math.sin(yaw)
            u, v = (gx - x) * c + (gy - y) * s, -(gx - x) * s + (gy - y) * c
            grid[(abs(u) <= a / 2 + cell * 0.3) & (abs(v) <= b / 2 + cell * 0.3)] = 0
        grid[0, :] = grid[-1, :] = grid[:, 0] = grid[:, -1] = 0
        with open(f"{self.folder}/map.pgm", "wb") as f:
            f.write(b"P5\n%d %d\n255\n" % (nx, ny) + grid[::-1].tobytes())
        with open(f"{self.folder}/map.yaml", "w") as f:
            f.write(
                f"image: map.pgm\nmode: trinary\nresolution: {cell}\norigin: [{lay.x0}, {lay.y0}, 0]\nnegate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.25\n"
            )

    # ---- Gazebo ----
    def lights(self, preset):
        """One large light from above. At night also a few lamps. The lamps under the roof are only painted: every real one costs time.
        Nothing here makes bright spots on shiny things: those come from the picture of the hall (room.py)."""
        night, o = self.w.night, []
        shadows = "false" if preset == "low" else "true"
        name, color, power, way = (
            ("moon", "0.50 0.62 0.95", 0.26, "0.35 0.30 -0.88")
            if night
            else ("roof", "1 0.975 0.93", 1.1, "0.20 0.28 -0.94")
        )
        o.append(
            f'<light type="directional" name="{name}"><visualize>false</visualize><cast_shadows>{shadows}</cast_shadows><pose>3 3 9 0 0 0</pose><diffuse>{color} 1</diffuse><specular>0 0 0 1</specular><intensity>{power}</intensity><direction>{way}</direction></light>'
        )
        for name, x, y, z, color, power, reach in self.lamps(preset):
            o.append(
                f'<light type="point" name="{name}"><visualize>false</visualize><pose>{x:.2f} {y:.2f} {z:.2f} 0 0 0</pose><cast_shadows>false</cast_shadows><diffuse>{color} 1</diffuse><specular>0 0 0 1</specular><attenuation><range>{reach}</range><constant>0.45</constant><linear>0.12</linear><quadratic>0.10</quadratic></attenuation><intensity>{power}</intensity></light>'
            )
        return "\n    ".join(o)

    def lamps(self, preset):
        """Night shift: the lamps of the hall, a green light at the charger and at the emergency exit."""
        if not self.w.night:
            return []
        lay, high = self.lay, w.WALL - 0.4
        o = [("charger_light", -0.30, 0.0, 0.50, "0.20 1.0 0.50", 0.5, 2.0)]
        exit_ = lay.zone("receiving")
        o.append(("exit_light", exit_["x"], lay.y1 - 0.35, 2.75, "0.25 1.0 0.45", 0.7, 3.2))
        room = {"low": 4, "balanced": 7, "high": 10}[preset] - len(o)
        # the lamps above the road first, then the others
        near = sorted(self.w.lamps, key=lambda p: (abs(p[1]) > 2.0, p[0]))
        road = [p for p in near if abs(p[1]) <= 2.0]
        rest = [p for p in near if abs(p[1]) > 2.0]
        if len(road) > room:
            road = road[:: math.ceil(len(road) / room)]
        rest = rest[:: max(1, math.ceil(len(rest) / max(1, room - len(road))))][: max(0, room - len(road))]
        return o + [
            (f"lamp_{i}", x, y, high, "1.0 0.78 0.52", 2.6, 6.8) for i, (x, y) in enumerate(road + rest)
        ]

    def sdf(self, preset):
        lay, world = self.lay, self.w
        ambient = "0.20 0.23 0.30" if world.night else "0.52 0.53 0.55"
        if preset == "low":
            ambient = (
                "0.26 0.29 0.36" if world.night else "0.60 0.61 0.63"
            )  # no reflections here, so a little more light
        self.window, self.normal_window = self.gui(ambient), self.normal_gui(ambient)
        glows = world.lit if world.night else ()
        visuals = [visual(m, f, preset, lit=m in glows) for m, f in self.main.items()] + (
            [visual(m, f, preset, prefix="d_") for m, f in self.decor.items()] if preset != "low" else []
        )
        solids = [
            f'<collision name="c_{f["name"]}"><pose>{f["x"]} {f["y"]} {f["z"] + f["size"][2] / 2:.4f} 0 0 {f["yaw"]}</pose><geometry><box><size>{" ".join(map(str, f["size"]))}</size></box></geometry></collision>'
            for f in world.fixed
        ]
        if world.slope:
            s = world.slope
            a = math.atan2(s["height"], s["length"])
            t = 0.05
            y, z = s["y"] - math.sin(a) * t / 2 * 1, s["height"] / 2 - math.cos(a) * t / 2
            solids.append(
                f'<collision name="c_ramp"><pose>{s["x"]} {y:.4f} {z:.4f} {-a:.5f} 0 0</pose><geometry><box><size>{s["width"]} {math.hypot(s["height"], s["length"]):.4f} {t}</size></box></geometry></collision>'
            )
        # The referee counts a bump when the robot really touches one of these. Not the floor, the ramp, the deck and shelves with
        # loose boxes: something always lies on them.
        touch = [f"c_{f['name']}" for f in world.fixed if f["bump"]]
        parts = "\n        ".join(solids + visuals + [bumper("bumps", touch)])
        middle = (lay.rack_x[0] + lay.rack_x[-1]) / 2
        return f"""<?xml version="1.0"?>
<!-- Made by build_map from maps/{world.s["name"]}.yaml. Change that file, not this one. -->
<sdf version="1.10">
  <world name="warehouse">
    <physics name="fast" type="ignored"><max_step_size>0.002</max_step_size><real_time_factor>1.0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"><dynamic_pose_hertz>50</dynamic_pose_hertz></plugin>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <scene><ambient>{ambient} 1</ambient><background>0.055 0.064 0.078 1</background><grid>false</grid><shadows>{"false" if preset == "low" else "true"}</shadows></scene>
    <gui fullscreen="0">
      {self.window}
    </gui>
    {self.lights(preset)}
    <model name="warehouse"><static>true</static><link name="link">
        <collision name="c_floor"><geometry><plane><normal>0 0 1</normal><size>80 80</size></plane></geometry><surface><friction><ode><mu>1</mu><mu2>1</mu2></ode></friction></surface></collision>
        {parts}
    </link></model>
    {self.screen("mission_board", middle, 2.20, "/game/board")}
    {self.movable(preset)}
    {self.carts(preset)}
  </world>
</sdf>
"""

    def screen(self, name, x, z, topic):
        """A big dot screen on the back wall. It shows the mission live."""
        return f"""<model name="{name}"><static>true</static><pose>{x} {self.lay.y1 - 0.08} {z} 0 0 0</pose><link name="link">
        <visual name="frame"><pose>0 0.03 0 0 0 0</pose><geometry><box><size>2.48 0.05 1.47</size></box></geometry><material><ambient>.03 .03 .035 1</ambient><diffuse>.03 .03 .035 1</diffuse></material></visual>
        <visual name="dots"><cast_shadows>false</cast_shadows><geometry><mesh><uri>meshes/board.obj</uri></mesh></geometry><material><ambient>.02 .02 .02 1</ambient><diffuse>.02 .02 .02 1</diffuse></material><plugin filename="DotScreen" name="wakebot_screen::DotScreen"><topic>{topic}</topic></plugin></visual>
      </link></model>"""

    def movable(self, preset):
        return "\n    ".join(model(m, self.looks[m["name"]], preset) for m in self.w.moving)

    def carts(self, preset):
        """Carts are moved by the traffic node. They have a body for the lidar and for bumps, but no gravity, so they are cheap to simulate."""
        routes = self.cart_routes()
        if not routes:
            return ""
        g = Shapes(seed=4)
        g.box(0, 0, 0.05, 0.92, 0.56, 0.13, "black", 0, 0.03)
        g.box(0, 0, 0.18, 0.88, 0.52, 0.025, "orange", 0, 0.01)
        for u in (-0.32, 0.32):
            for v in (-0.23, 0.23):
                g.box(u, v, 0.0, 0.13, 0.04, 0.07, "black", 0, 0.01)
        for e in (-1, 1):
            g.box(e * 0.461, 0, 0.10, 0.004, 0.42, 0.03, "light_green")
        self.w.carton(g, -0.12, 0, 0.205, w.SIZES["L"], 0, 1)
        self.w.carton(g, 0.31, 0.02, 0.205, w.SIZES["S"], math.pi / 2, 0)
        files = g.write(f"{self.folder}/meshes", "cart_", looks.styles())
        shapes = "\n        ".join(visual(k, f, preset, moves=True) for k, f in files.items())
        o = []
        for r in routes:
            (x, y), (x2, y2) = r["points"][0], r["points"][-1]
            o.append(
                f"""<model name="{r["name"]}"><pose>{x} {y} 0.005 0 0 {math.atan2(y2 - y, x2 - x):.4f}</pose><link name="link"><gravity>false</gravity>
        <inertial><mass>40</mass><inertia><ixx>2</ixx><iyy>4</iyy><izz>5</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
        <collision name="c"><pose>0 0 0.27 0 0 0</pose><geometry><box><size>0.92 0.56 0.44</size></box></geometry></collision>
        {bumper("bumps", ["c"])}
        {shapes}
      </link><plugin filename="gz-sim-velocity-control-system" name="gz::sim::systems::VelocityControl"><topic>/traffic/{r["name"]}</topic></plugin></model>"""
            )
        return "\n    ".join(o)

    def view(self):
        """The camera of the window at the start: x, y, z, pitch, yaw. The robot in front, and the hall behind it."""
        x, y, z, tx, ty = -1.3, -2.5, 2.1, 1.3, 0.9  # the robot starts at 0, 0
        pitch, yaw = math.atan2(z, math.dist((x, y), (tx, ty))), math.atan2(ty - y, tx - x)
        return x, y, z, pitch, yaw

    def normal_gui(self, ambient):
        """The window that every Gazebo user knows. The robot's camera stands where the component inspector usually is."""
        x, y, z, pitch, yaw = self.view()

        def prop(**values):
            kind = lambda v: "bool" if isinstance(v, bool) else "string" if isinstance(v, str) else "double"
            text = lambda v: str(v).lower() if isinstance(v, bool) else v
            return "".join(f'<property type="{kind(v)}" key="{k}">{text(v)}</property>' for k, v in values.items())

        def part(file, name, inside="", at=(), **values):
            lines = "".join(f'<line own="{a}" target="{a}"/>' for a in at)
            anchors = f'<anchors target="3D View">{lines}</anchors>' if at else ""
            bar = {"showTitleBar": False} | values
            return f'<plugin filename="{file}" name="{name}"><gz-gui><title>{name}</title>{prop(**bar)}{anchors}</gz-gui>{inside}</plugin>'

        float_ = dict(state="floating", resizable=False)
        tiny = dict(float_, width=5, height=5)
        tool = lambda x, y, w_: dict(float_, x=x, y=y, width=w_, height=50, cardBackground="#777777")
        scene = (
            f"<engine>ogre2</engine><scene>scene</scene><ambient_light>{ambient}</ambient_light>"
            "<background_color>0.8 0.8 0.8</background_color>"
            f"<camera_pose>{x:.2f} {y:.2f} {z:.2f} 0 {pitch:.3f} {yaw:.3f}</camera_pose>"
            "<camera_clip><near>0.05</near><far>100</far></camera_clip>"
        )
        o = [part("MinimalScene", "3D View", scene, state="docked")]
        for file, name in (
            ("EntityContextMenuPlugin", "Entity context menu"),
            ("GzSceneManager", "Scene Manager"),
            ("InteractiveViewControl", "Interactive view control"),
            ("CameraTracking", "Camera Tracking"),
            ("MarkerManager", "Marker manager"),
            ("SelectEntities", "Select Entities"),
            ("Spawn", "Spawn Entities"),
            ("VisualizationCapabilities", "Visualization Capabilities"),
        ):
            o.append(part(file, name, **tiny))
        play = "<play_pause>true</play_pause><step>true</step><start_paused>false</start_paused><use_event>true</use_event>"
        stats = "".join(
            f"<{k}>true</{k}>" for k in ("sim_time", "real_time", "real_time_factor", "iterations")
        )
        camera = "<topic>ptz_camera/image</topic><topic_picker>false</topic_picker>"
        o += [
            part("WorldControl", "World control", play, ("left", "bottom"), height=72, z=1, **float_),
            part("WorldStats", "World stats", stats, ("right", "bottom"), width=290, height=110, z=1, **float_),
            part("Shapes", "Shapes", **tool(0, 0, 300)),
            part("Lights", "Lights", **tool(300, 0, 150)),
            part("TransformControl", "Transform control", **tool(0, 50, 250)),
            part("Screenshot", "Screenshot", **tool(250, 50, 50)),
            part("CopyPaste", "CopyPaste", **tool(300, 50, 100)),
            part("ImageDisplay", "Robot camera", camera, showTitleBar=True, state="docked"),
            part("EntityTree", "Entity tree", state="docked"),
            # without this one, Gazebo sometimes hangs when you close the window
            part("WarehousePanel", "Wakebot Warehouse", "<quiet>true</quiet>", **tiny),
        ]
        return "\n".join(o)

    def gui(self, ambient):
        """A clean window: the 3D view, the robot's camera, play and pause, and our own printed slips (package wakebot_window)."""
        lay = self.lay
        x, y, z, pitch, yaw = self.view()
        bare = '<property type="bool" key="showTitleBar">false</property><property type="bool" key="resizable">false</property>'
        tiny = (
            bare
            + '<property type="double" key="height">5</property><property type="double" key="width">5</property><property type="string" key="state">floating</property>'
        )
        o = [
            f'<plugin filename="MinimalScene" name="3D View"><gz-gui><title>3D View</title>{bare}<property type="string" key="state">docked</property></gz-gui><engine>ogre2</engine><scene>scene</scene><ambient_light>{ambient}</ambient_light><background_color>0.055 0.064 0.078</background_color><camera_pose>{x:.2f} {y:.2f} {z:.2f} 0 {pitch:.3f} {yaw:.3f}</camera_pose><camera_clip><near>0.05</near><far>100</far></camera_clip></plugin>'
        ]
        for file, name in (
            ("GzSceneManager", "Scene Manager"),
            ("InteractiveViewControl", "Interactive view control"),
            ("MarkerManager", "Marker manager"),
        ):
            o.append(f'<plugin filename="{file}" name="{name}"><gz-gui>{tiny}</gz-gui></plugin>')

        def panel(file, name, w_, h, anchors, extra):
            lines = "".join(f'<line own="{a}" target="{a}"/>' for a in anchors)
            o.append(
                f'<plugin filename="{file}" name="{name}"><gz-gui><title>{name}</title>{bare}<property type="double" key="height">{h}</property><property type="double" key="width">{w_}</property><property type="double" key="z">1</property><property type="string" key="state">floating</property><anchors target="3D View">{lines}</anchors></gz-gui>{extra}</plugin>'
            )

        panel(
            "WorldControl",
            "World control",
            64,
            64,
            ("left", "bottom"),
            "<play_pause>true</play_pause><step>false</step><start_paused>false</start_paused>",
        )
        panel(
            "ImageDisplay",
            "Robot camera",
            330,
            262,
            ("right", "top"),
            "<topic>ptz_camera/image</topic><topic_picker>false</topic_picker>",
        )
        # high things can hide the robot from the camera, so the window has to know them
        high = [
            (f["x"], f["y"], f["yaw"], *f["size"][:2], f["z"], f["z"] + f["size"][2])
            for f in self.w.fixed
            if f["z"] + f["size"][2] > 0.40
        ]
        numbers = " ".join(f"{v:g}" for h in high for v in h)
        panel(
            "WarehousePanel",
            "Wakebot Warehouse",
            620,
            480,
            ("left", "top"),
            f"<area>{lay.x0} {lay.y0} {lay.x1} {lay.y1}</area><boxes>{numbers}</boxes>",
        )
        return "\n      ".join(o)


def build(settings, folder):
    os.makedirs(folder, exist_ok=True)
    world = w.World(settings).build()
    Writer(world, folder).write()
    return world
