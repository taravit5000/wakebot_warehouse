# Change the environment (optional)

The project has three warehouses: easy, medium and hard. If you want a different one, copy a settings file and change the numbers. The 3D world is then built for you. You don't need this for the lessons.

<img src="media/easy_small.jpg" alt="The easy warehouse: 2 aisles, day" width="49%"> <img src="media/hard_small.jpg" alt="The hard warehouse: 6 aisles, night" width="49%">

Both come from the same kind of file. Left: `aisles: 2`, `light: day`. Right: `aisles: 6`, `light: night`.

**1. Copy a file**

```bash
cp src/wakebot_warehouse/maps/easy.yaml src/wakebot_warehouse/maps/my_warehouse.yaml
```

**2. Open `my_warehouse.yaml` in an editor and change some lines**

```yaml
name: my_warehouse
aisles: 4
light: night
```

**3. Build and start it**

```bash
colcon build
source install/setup.bash
ros2 launch wakebot_warehouse warehouse.launch.py map:=my_warehouse
```

## All settings

| Setting | What it does |
|---|---|
| `aisles`, `bays`, `blocks` | How big the storage is: 1 to 8 aisles, 1 to 6 sections, 1 or 2 rows |
| `light` | `day` or `night` |
| `line` | `full` or `worn` (with gaps) |
| `closed_aisles` | For example `[B, E]` |
| `carts` | 0 to 6 other vehicles. Small maps have fewer routes, so fewer carts |
| `deck` | `true`: a raised floor with a ramp |
| `arrangement` | `organized`: straight rows, heavy boxes low, group A (needed often) near the road. `randomized`: anywhere |
| `movable_boxes` | Loose boxes in RECEIVING, 0 to 6 |
| `movable_stops` | For example `[A1]`: here all boxes are loose, on real shelves. For robot arms. A few stops are fine, many are slow |
| `missing_labels`, `dirty_labels` | How many boxes have no label, or a label that is half covered with tape. Real warehouses are not perfect |
| `seed` | Another number fills the shelves in another way |

## Missions

```yaml
missions:
  - {name: My mission, text: "Go to B2, then park", goals: [B2, P1], stand: true}
```

A goal is a zone (`Z01`), a stop (`B2`), a parking bay (`P1`, `P2`), `box` (stop at a new stop and read the label of any box there) or `sort` (push a loose box into the field with its letter). With `stand: true` the robot must stand still at the end.

The sizes of the boxes are in `src/wakebot_warehouse/config/boxes.yaml` ([more](boxes.md)).

## Is it a good map?

`colcon test` checks every map in the folder: is every mission possible, and does nothing stand in the way? `colcon test-result --verbose` shows the result.
