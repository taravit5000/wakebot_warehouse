# What is real, and what is not?

This table shows which parts are simulated with physics, which are measured by the robot, and which are simplified or missing.

| Part | How it works here | Kind |
|---|---|---|
| Wheels | Each of the 4 wheels is a motor with a limit of 0.25 Nm and 52.5 rad/s. So the top speed is 2.1 m/s. The floor holds only along the roller, so the robot drives, slides and turns like a real Mecanum robot. The rollers are not separate parts | physics |
| Wheel odometry | Calculated from the measured wheel speeds. It drifts when wheels slip | measured |
| Lidar, cameras, motion sensor | Drawn from the 3D world, with noise (lidar 1 cm). The noise is typical for cheap sensors, not measured on one real part | measured |
| Blue line | Blue pixels of the front camera | measured |
| Box labels | Read from the camera picture with OpenCV. Too far, too dark or hidden: not readable | measured |
| Loose boxes, ball, drums | Mass, friction, contact | physics |
| Boxes on shelves | Part of the shelf. `movable_stops` makes them loose ([how](boxes.md)) | fixed |
| Carts | Drive between two points and stop for the robot. They know the true positions | scripted |
| Clock | Time in the warehouse, not of your watch. So a slow computer is not unfair | referee |
| Bumps | A contact sensor on shelves, walls, tables and carts. Not on the pallet and the shelves that carry loose boxes | referee |
| Finished places, best times | From the true position | referee |
| Start again | The robot and the boxes are put back. The odometry does not notice | referee |
| Battery on the screen | Always 87 % | not simulated |
| Heat, voltage, broken parts | | not simulated |
| Light and shade | Shade of fixed things is painted when the map is built. Only moving things throw a live shadow | look only |
| Wheel sound | Calculated from the wheel speeds. Knocks need the true positions | sound only |

**One rule for your own robot:** topics that begin with `/game` belong to the referee. A real robot does not have them, so do not use them to drive.

## The robot that plays by itself

`autopilot:=true` starts [`autopilot`](../src/wakebot_warehouse/scripts/autopilot). It is an example, about 400 lines of Python and four helper files, and it uses only sensors:

1. **Where am I?** The lidar picture is compared with the floor plan ([`where.py`](../src/wakebot_warehouse/wakebot_warehouse/where.py)). At the start the robot searches the whole hall. The blue line corrects the last centimetres ([`line.py`](../src/wakebot_warehouse/wakebot_warehouse/line.py)), the wheels fill the time in between.
2. **Which way?** The shortest way along the line ([`route.py`](../src/wakebot_warehouse/wakebot_warehouse/route.py)).
3. **What is in the way?** The lidar ([`around.py`](../src/wakebot_warehouse/wakebot_warehouse/around.py)). The robot may drive up to 70 cm beside the line. For every distance it asks two questions: how far could I drive there, and can I slide over to it from here? One last check makes sure that it can still brake before it touches something. It waits for carts, and after 6 seconds it looks for another way. That is how it finds out that an aisle is closed.
4. **Where is a box?** It stops, turns the camera left and right, and reads a label. When there is none, it creeps along the shelf.

It knows the floor plan and the order from the referee ("go to A2"). It does **not** know its true position, the list of the boxes, the carts or the closed aisles.

What it cannot do: sort boxes, look behind things, plan the shortest tour through many stops, or squeeze. It is 38 cm wide and wants 5 cm on both sides. When a box leaves less than 48 cm, it stops and says *blocked*.

You want to try your own rule for driving around things? [`flat_world.py`](../src/wakebot_warehouse/test/flat_world.py) is a flat world without Gazebo. It uses the real rules of the robot and of the carts, and one tour takes about 4 seconds instead of 2 minutes:

```bash
python3 src/wakebot_warehouse/test/flat_world.py easy 100        # two boxes on the line
python3 src/wakebot_warehouse/test/flat_world.py medium 100 1    # one box, and the carts drive
```

## Checked

`ros2 run wakebot_warehouse verify` compares what the robot measures with the truth. Results on 1 January 2027:

| Check | Result |
|---|---|
| Wheel odometry against the true way (forward, sideways, turning, diagonal) | wrong by less than 1 % (three series: 0.0 to 0.8 %) |
| Speed that the robot reaches | 100 % of the command |
| Wheel speeds against the Mecanum formula | wrong by less than 0.05 % |
| Driving past a shelf at 3 cm, a slow crash, a fast crash | 0, 1 and 1 bumps counted |
| Clock of the mission | less than 0.2 s wrong after 4 s (it is sent 5 times per second), and it stops during a pause |
| Labels read at the 6 stops, camera turning left and right | 31 read, 0 wrong, at least one at every stop |
| Position from the lidar, at 7 places | wrong by 1.6 to 1.8 cm and 0.1 degrees, worst 3.4 cm |
| A 2 kg box, pushed by the robot | moved 0.72 m, then stood still |

`ros2 run wakebot_warehouse experiments` repeats the easy mission *Full shift* (6 labels, then back to the charger) and changes something every time:

| What changes | Runs | Finished | Labels read | Bumps | Time (s) |
|---|---|---|---|---|---|
| nothing | 3 | 3 | 18 of 18 | 0 | 72 to 73 |
| the robot starts at another place, turned any way | 4 | 4 | 24 of 24 | 0 | 69 to 74 |
| other boxes on the shelves, two arrangements | 4 | 4 | 24 of 24 | 0 | 72 to 73 |
| every second label is missing or covered with tape | 3 | 3 | 18 of 18 | 0 | 74 to 75 |
| night light and a worn line | 2 | 2 | 12 of 12 | 0 | 72 |
| two boxes stand on the line | 4 | **3** | 21 of 24 | 0 | 75 to 82 |
| a cart drives on the road | 2 | 2 | 12 of 12 | 0 | 74 to 76 |
| night, other boxes, 20 bad labels, two boxes on the line, another start | 3 | 3 | 18 of 18 | 0 | 71 to 72 |
| the simulation runs at 20 % speed | 1 | 1 | 6 of 6 | 0 | 73 |

25 of 26 runs finished on 1 January 2027 ([all results](experiments.csv)). In the other one, a big box left only 46 cm in front of an aisle. The robot wants 48 cm, and the run was stopped after 300 seconds. In an earlier series it squeezed through the same place after 226 seconds.

The robot was on average 4 cm away from the place where it thought it was, and never more than 9 cm. In the slow run it was less than 2 cm, so most of it is the time that the messages need.

An earlier version did not look so good. It got stuck next to boxes on the line in 2 of 3 runs. In the medium warehouse it touched the barrier, waited for a cart that waited for the robot, and once it thought that it was in another part of the hall. These cases are tests now (`pixi run test`).

All other missions, each once with the final version, without a bump:

| Warehouse | Missions | Time of each mission (s) |
|---|---|---|
| Easy | 1 to 5 | 6, 18, 42, 7, 15 |
| Medium | 1 to 5 | 37, 56, 32, 21, 104 (80 when no cart is in the way) |
| Hard | 1 to 4 | 63, 66, 27, 101 |

In the flat world we tried many more halls: 120 tours on *easy* with two boxes on the line, and 80 tours each on *medium* and *hard* with moving carts. No bump. 273 of 280 tours were finished. In the other 7, a big box left only 46 or 47 cm in front of an aisle.

These are results in simulation. A real robot has more problems: dirt, light, worn wheels, people.
