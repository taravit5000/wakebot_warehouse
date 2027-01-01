# Bring your own robot

The warehouse does not depend on our robot. The clock, the missions, the bumps and the traffic work with any Gazebo model.

**1. Open the warehouse without a robot.** Tell it the name that your robot will have:

```bash
ros2 launch wakebot_warehouse easy.launch.py spawn_robot:=false robot:=my_robot
```

**2. Put your robot in**, in a second terminal:

```bash
ros2 run ros_gz_sim create -name my_robot -file my_robot.urdf -z 0.05
```

The start is at x = 0, y = 0. The robot should look along x.

**3. Connect your sensors and wheels** with `ros_gz_bridge`, as you do in every Gazebo project.

To play missions with boxes, a camera must publish on `/ptz_camera/image` or `/camera/image`. The label reader does the rest.

## Sizes to plan with

| | |
|---|---|
| Main road | 1.6 m wide |
| Aisles | 1.5 m between the shelves |
| Shelves | 0.13, 0.55 and 0.97 m high, 0.48 m deep |
| Boxes | S 300 x 200 x 150 mm, 1 kg. M 400 x 300 x 200 mm, 2 kg. L 600 x 400 x 300 mm, 5 kg ([more](boxes.md)) |
| Crates | 400 x 300 x 213 mm, 1.3 kg |
| Pallets | 120 x 80 x 14.4 cm |
| Ramp (medium) | about 10 degrees, 0.9 m wide |

## A face for your robot

Our robot shows its status on a small screen. Your program can set it: send one of `idle`, `ready`, `navigating`, `searching`, `detected:BOX-014`, `waiting`, `charging`, `done`, `blocked` on `/robot/status` (std_msgs/String), at least every two seconds.

## Robot arms and forklifts

The boxes on the shelves are part of the building, because that is much faster. For an arm, set `movable_stops: [A1]` in the [map file](make-a-map.md): then all boxes at stop A1 are loose and stand on real shelves. Or put a box where you need it: `ros2 run wakebot_warehouse add_box M 3 0`. Sizes, masses and grip forces: [the boxes](boxes.md).

Nobody has tested an arm in this warehouse yet. Holding a box by friction is hard for every simulator, so start with the small box and tell us how it goes.
