# Reference for programmers

## Topics

These are always there. They have the usual names, as on other robots:

| Topic | Type | |
|---|---|---|
| `/cmd_vel` | geometry_msgs/TwistStamped | send: drive (forward, left, turn). The older geometry_msgs/Twist works too |
| `/pan_tilt_controller/commands` | std_msgs/Float64MultiArray | send: moving camera [pan, tilt] in rad |
| `/robot/status` | std_msgs/String | send: what the face shows ([list](own-robot.md#a-face-for-your-robot)) |
| `/sound/command` | std_msgs/String | send: `mute` or `volume 0.4` |
| `/odom` | nav_msgs/Odometry | wheel odometry |
| `/scan` | sensor_msgs/LaserScan | lidar, 0.166 m above the floor |
| `/imu` | sensor_msgs/Imu | |
| `/camera/image`, `/camera/depth_image`, `/camera/points` | sensor_msgs | front camera with depth |
| `/ptz_camera/image` | sensor_msgs/Image | moving camera |

The coordinate frames on `/tf` have the usual names: `map` (with Nav2 or SLAM), `odom`, `base_footprint`, and one for every sensor.

```mermaid
flowchart LR
    you["your node"]
    nav["Nav2"]
    key["teleop_twist_keyboard"]
    drive["drive<br>speed limits"]
    control["ros2_control<br>mecanum_drive_controller"]
    gz["Gazebo"]
    sensors["lidar, cameras, IMU"]
    you -- "/cmd_vel" --> drive
    nav -- "/cmd_vel" --> drive
    key -- "/cmd_vel" --> drive
    drive --> control -- "wheel speeds" --> gz --> sensors
    sensors -- "/scan, /camera/image, /imu" --> you
    control -- "/odom, /tf" --> you
```

## Start a warehouse

```bash
ros2 launch wakebot_warehouse easy.launch.py
```

`medium.launch.py` and `hard.launch.py` work the same way. For your own map: `ros2 launch wakebot_warehouse warehouse.launch.py map:=my_warehouse`

| Option | |
|---|---|
| `graphics:=low` | or `balanced`, `high`. Normal is `auto`: `low` without a real graphics card, else `balanced` |
| `nav:=true` | Nav2 and RViz |
| `slam:=true` | make the map yourself, with RViz. Without missions |
| `game:=true` | [the game](#the-game): missions, a clock, and keys that drive |
| `sound:=false`, `volume:=0.3`, `record:=sound.wav` | the sound |
| `gui:=false` | no Gazebo window |
| `rviz:=true` | open RViz also without Nav2 |
| `spawn_robot:=false robot:=my_robot` | [bring your own robot](own-robot.md) |

You can use several together. `--show-args` shows the list in your terminal.

## The game

`game:=true` adds a referee. It gives the robot missions, keeps the clock and counts the bumps. Use it to test your own code, or only for fun.

```bash
ros2 launch wakebot_warehouse easy.launch.py game:=true keys:=code     # only your program drives
ros2 launch wakebot_warehouse easy.launch.py game:=true                # you drive with the keys
```

| Option | |
|---|---|
| `mission:=3` | start with this mission |
| `keys:=code` | the arrow keys do not drive, all other keys work |
| `speed:=0.4` | m/s, how fast the keys drive (normal: 0.25) |
| `autopilot:=true` | a finished robot brain plays. [How it works](how-it-works.md#the-robot-that-plays-by-itself) |

Click on the window first. The list of the keys is at the left:

| Key | | Key | |
|---|---|---|---|
| Up, Down | forward, back | V, or 1 2 3 4 | view: free, behind the robot, robot eyes, from above |
| Left, Right | turn | Mouse | drag moves the view, Shift + drag turns it, the wheel comes closer |
| Q, E | slide sideways | J L I K, U | turn the robot's camera, straight ahead. Or drag its picture |
| + - | speed, 0.1 to 2.1 m/s | C, or the wheel on the picture | camera picture: bigger, away |
| R, N, P | again, next, previous mission | M, H | sound off, hide the notes |
| F | free drive without a clock | X | close everything |

Click on a box and you get its label: number, size, mass, and how hard a gripper has to press. Every bump adds 5 seconds to your time.

These topics exist only in the game:

| Topic | Type | |
|---|---|---|
| `/game/command` | std_msgs/String | send: `restart`, `next`, `previous`, `free`, `view`, a mission number, or `start 1.5 0.2 90` (x, y, turn) |
| `/game/state`, `/game/events` | std_msgs/String | mission, clock, checkpoints, bumps (JSON), messages |
| `/labels` | vision_msgs/Detection2DArray | box labels that a camera reads now, up to 8 times per second |
| `/robot/pose` | geometry_msgs/PoseStamped | only with `autopilot:=true`: where the robot thinks it is |
| `/game/poses` | tf2_msgs/TFMessage | the **true** positions. Only for checks: a real robot does not have this |

After *again*, the odometry does not go back to zero.

## Programs

| Start with `ros2 run wakebot_warehouse` ... | |
|---|---|
| `add_box M 3 0` | put a box into the open warehouse: size, x, y, turn |
| `benchmark` | how fast is it on this computer? Options: `--maps easy medium hard`, `--presets low`, `--no-window`, `--record` |
| `verify` | compare wheels, clock, bumps, labels, lidar and boxes with the truth |
| `experiments` | repeat one mission many times with changes. `--list` shows them |

`ros2 launch wakebot_description display.launch.py` shows only the robot in RViz, with sliders for its joints. `ros2 launch wakebot_description sim.launch.py` puts it on an empty floor in Gazebo.

`colcon test` checks all maps, missions, sounds and examples. It takes a few minutes. `colcon test-result --verbose` shows the result.

## Files

| Folder | What is in it |
|---|---|
| `src/wakebot_warehouse` | warehouses, missions, Nav2 settings. `layout.py` has the numbers, `products.py` the boxes, `world.py` the shapes, `looks.py` the colours, `shade.py` the light, `sdf.py` writes the files |
| `src/wakebot_window` | the printed notes, the views and the keys in the Gazebo window (C++ and QML) |
| `src/wakebot_description` | the robot: URDF, 3D shapes, controllers |
| `src/wakebot_screen` | the dot screen on the robot and on the wall |
| `src/wakebot_sound` | the live sound: motors, knocks, floors |
| `src/my_robot` | your own package: [six ideas to try](ideas.md) |
| `setup.bash`, `pixi.toml`, `tools` | they get ROS 2 Jazzy for computers that don't have it. With your own ROS 2 Jazzy you don't need them |

Each built map has `scene.json`: all zones, stops, lines, boxes and obstacles as numbers. `products.csv` has the boxes as a table, `map.yaml` is the map for Nav2.

## Graphics presets

| | low | balanced | high |
|---|---|---|---|
| Shade of shelves, walls and boxes | painted | painted | painted |
| Shadows of moving things | no | yes | yes |
| Reflections on floor and metal | no | yes | yes |
| Small decoration | no | yes | yes |
| Lamps at night | 4 | 7 | 10 |
| Cameras | 320 x 240, 10 per second | 640 x 480, 15 per second | 640 x 480, 30 per second |
| Lidar points | 360 | 720 | 720 |

The physics is the same in all three: 500 steps per second in the warehouse.

This is how fast it runs on a computer with two processor cores and no graphics card, without the window, while the robot drives by itself. 100 % is real time. We have no numbers from a graphics card yet.

| | low | balanced | high |
|---|---|---|---|
| easy | 58 % | 19 % | 12 % |
| medium | 52 % | 19 % | 10 % |
| hard | 43 % | 15 % | 9 % |

## With your installed ROS 2 Jazzy

On Ubuntu 24.04 with [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/Installation.html) this is a workspace like every other. Don't use `setup.bash` from this folder. Type this instead:

```bash
source /opt/ros/jazzy/setup.bash
rosdep update
rosdep install --from-paths src --ignore-src -y
source /opt/ros/jazzy/setup.bash    # again, so that the terminal finds the Gazebo that rosdep installed
colcon build
source install/setup.bash
ros2 launch wakebot_warehouse easy.launch.py
```

Or put this folder into the `src` folder of the workspace that you already have, for example `~/ros2_ws/src`.

Update your system first, because the Python part of Gazebo only came into the ROS packages in September 2026. GitHub builds the project this way and runs the tests after every change, but without the Gazebo window. If you use it like this on a real PC, [tell us how it went](CONTRIBUTING.md).
