<div align="center">

<img src="docs/media/banner.jpg" alt="Wakebot Warehouse: a warehouse for ROS 2 and Gazebo. You write the brain of the robot." width="100%">

# Wakebot Warehouse

[![ROS 2 Jazzy](https://img.shields.io/badge/ROS_2-Jazzy-22314E?style=flat-square&logo=ros&logoColor=white)](https://docs.ros.org/en/jazzy/)
[![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-F58113?style=flat-square)](https://gazebosim.org/docs/harmonic/)
[![Ubuntu 22.04 and 24.04](https://img.shields.io/badge/Ubuntu-22.04_|_24.04-E95420?style=flat-square&logo=ubuntu&logoColor=white)](#which-computer)
[![Nav2 and SLAM](https://img.shields.io/badge/Nav2_%2B_SLAM-included-2F6DB5?style=flat-square)](#use-it-your-way)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-4C7A4C?style=flat-square)](LICENSE)

**Learn robotics with a robot that does nothing, until your code tells it what to do.**

[Quick start](#quick-start) · [Lessons](#learn-by-writing-the-missing-lines) · [Robot and CAD](#the-robot-with-cad-files) · [Warehouses](#three-warehouses) · [How it works](#how-it-works) · [Docs](#documentation) · [Contribute](#contribute)

</div>

<br>

<img src="docs/media/obstacles.gif" alt="The robot drives around two boxes. At the right: the picture of its camera, and the points that its lidar measures" width="100%">

<p align="center"><sub>The finished program of lesson 3, running in the simulation. Left: the warehouse. Right: what the robot sees with its camera and its lidar.</sub></p>

## What is this?

A complete warehouse in Gazebo, and a robot with four Mecanum wheels, a lidar, a depth camera and a moving camera. It starts like the TurtleBot simulation: one command, a normal Gazebo window, and the usual ROS 2 topics.

- **No hardware, no password, no broken system.** ROS 2 Jazzy and Gazebo install into one folder. It also runs next to the ROS 2 Humble that you already have.
- **You write the brain.** Six lessons, from your first publisher to a robot that does a whole job alone. The important lines are missing, and there are hints, but no finished answers.
- **Real tools.** Nav2, SLAM Toolbox, ros2_control, RViz and OpenCV. What you learn here works on other robots too.
- **A real robot design.** All sizes, and [CAD files to download](cad): STEP, STL, a drawing and a parts list.
- **Checked, not only pretty.** Wheels, lidar, cameras and contacts are [compared with the truth](#can-i-trust-it).
- **Your own warehouse from one text file.** Aisles, light, boxes, carts, ramps: change a number, build, drive.

## Quick start

You need Linux (64 bit) and about 8 GB of free disk. A graphics card helps, but it is not necessary.

```bash
git clone https://github.com/taravit5000/wakebot_warehouse.git
cd wakebot_warehouse
source setup.bash                 # gets ROS 2 Jazzy and Gazebo, only the first time (1.3 GB)
colcon build
source install/setup.bash
ros2 launch wakebot_warehouse easy.launch.py
```

If `setup.bash` asks for Pixi, a small program for downloads, copy the line that it shows you, and try again. Do you have your own ROS 2 Jazzy on Ubuntu 24.04? [Use that instead](docs/reference.md#with-your-installed-ros-2-jazzy).

Now drive the robot from a second terminal:

```bash
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

Hold **i** to drive, **j** and **l** to turn, **Shift + J** and **Shift + L** to slide sideways.

<details>
<summary><b>What you should see</b></summary>
<br>

![The normal Gazebo window with the warehouse, the robot and the picture of its camera](docs/media/window.jpg)

Something else? [Troubleshooting](docs/troubleshooting.md) has the answers that we know.
</details>

## Learn by writing the missing lines

The package [`src/my_robot`](src/my_robot) belongs to you. Every lesson is a real ROS 2 program with a few gaps:

```python
def decide(self, points, free):
    """Returns the speed forward and to the left."""
    # YOUR CODE 3: what to do when something is in the way, nearer than 1 metre.
    # Choose a side, slide there, and drive slowly forward until the way is free again.
```

| | Lesson | You learn | The robot |
|:-:|---|---|---|
| 1 | [A publisher](docs/lessons.md#lesson-1-a-publisher) | node, topic, message, timer | drives to RECEIVING |
| 2 | [A subscriber](docs/lessons.md#lesson-2-a-subscriber) | callback, odometry, P controller | stops within 3 cm |
| 3 | [The lidar](docs/lessons.md#lesson-3-the-lidar) | 360 distances, geometry, decisions | drives around boxes |
| 4 | [The camera](docs/lessons.md#lesson-4-the-camera) | OpenCV, PD controller | follows the blue line |
| 5 | [Service, parameter, launch file](docs/lessons.md#lesson-5-a-service-a-parameter-and-a-launch-file) | how big ROS 2 systems are built | waits for your order |
| 6 | [A state machine](docs/lessons.md#lesson-6-a-state-machine) | states and rules | does a whole job alone |

Never used ROS 2? Begin with [your first hour](docs/first-steps.md).

<table>
<tr>
<td width="50%"><img src="docs/media/line.gif" alt="The robot follows the blue line with its camera"></td>
<td width="50%"><img src="docs/media/sensors.png" alt="Front camera, depth, lidar and box labels, as the robot sees them"></td>
</tr>
<tr>
<td align="center"><sub>Lesson 4: camera, OpenCV and a PD controller</sub></td>
<td align="center"><sub>Real sensor data from the simulation: colour, depth, lidar, box labels</sub></td>
</tr>
</table>

## The robot, with CAD files

<table>
<tr>
<td width="50%"><img src="docs/media/robot.jpg" alt="The robot: four Mecanum wheels, lidar, two cameras, screen, emergency stop"></td>
<td width="50%"><img src="docs/media/robot_exploded.png" alt="All main parts of the robot, pulled apart"></td>
</tr>
</table>

| | | | |
|---|---|---|---|
| **Size** | 388 x 376 x 177 mm | **Lidar** | 360 degrees, 12 m |
| **Mass** | 7.1 kg, with battery | **Front camera** | colour and depth |
| **Wheels** | 4 Mecanum wheels, 80 mm | **Moving camera** | turns 90 degrees, tilts from -30 to 60 |
| **Wheelbase, track** | 200 mm, 260 mm | **Other sensors** | IMU, wheel encoders |
| **Top speed** | 2.1 m/s in simulation | **Screen** | 7 inch, shows what the robot does |

A Mecanum wheel has rollers at 45 degrees. So the robot can drive sideways and diagonally, and turn at the same time, without steering.

**[Open the CAD folder](cad)**: the whole robot as STEP, a 3D view that you can turn with the mouse, single parts, cut files for the laser, a parts list, and this drawing:

<details>
<summary><b>Drawing with all main dimensions</b></summary>
<br>

![Top, side and front view with dimensions in mm](docs/media/robot_drawing.png)
</details>

The robot has not been built yet. Read [what to check first](cad/README.md#before-you-build-it).

## Three warehouses

| Easy | Medium | Hard |
|:-:|:-:|:-:|
| ![easy](docs/media/easy_small.jpg) | ![medium](docs/media/medium_small.jpg) | ![hard](docs/media/hard_small.jpg) |
| **Follow the line.** 2 aisles, a clear blue line, a testing area with loose boxes | **Choose the route.** 4 aisles, one of them closed, two carts on the road, a ramp | **Night shift.** 6 long aisles in the dark, a worn line, more carts |
| Control, vision, lidar | Mapping, Nav2, planning | Sensor fusion, planning many stops |
| `easy.launch.py` | `medium.launch.py` | `hard.launch.py` |

Every box has a size on the 600 x 400 mm grid of real transport boxes, a mass, and an AprilTag label that a camera can read. [More about the boxes](docs/boxes.md)

## Use it your way

Add one of these to the launch command, for example `ros2 launch wakebot_warehouse medium.launch.py nav:=true`

| Option | What happens |
|---|---|
| `nav:=true` | Nav2 and RViz open. Click *Nav2 Goal*, then a place on the map, and the robot goes there |
| `slam:=true` | You make the map yourself: drive around, and it grows in RViz |
| `rviz:=true` | See what the lidar and the cameras see |
| `game:=true` | Missions and a clock, to test your code. With `keys:=code`, only your program can drive. [More](docs/reference.md#the-game) |
| `map:=my_warehouse` | [Your own warehouse](docs/make-a-map.md), made from one text file (with `warehouse.launch.py`) |
| `spawn_robot:=false` | [Bring your own robot](docs/own-robot.md) |

## How it works

Your program reads topics and sends one: `/cmd_vel`. It does not know that the world is simulated. That is why the same ideas work on a real robot.

```mermaid
flowchart LR
    subgraph brain["The brain: choose one"]
        you["<b>Your code</b><br>src/my_robot"]
        nav["Nav2"]
        key["teleop_twist_keyboard"]
    end
    subgraph robot["The robot: wakebot_description"]
        drive["drive<br>limits and smooths"]
        control["ros2_control<br>Mecanum controller"]
    end
    subgraph world["The world: wakebot_warehouse"]
        gz["Gazebo<br>physics, 500 steps per second"]
        sensors["lidar, cameras, IMU<br>with noise"]
    end
    you -- "/cmd_vel" --> drive
    nav -- "/cmd_vel" --> drive
    key -- "/cmd_vel" --> drive
    drive --> control -- "4 wheel speeds" --> gz --> sensors
    sensors -- "/scan  /camera/image  /imu" --> brain
    control -- "/odom  /tf" --> brain
```

| Topic | Type | |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/TwistStamped` or `Twist` | send: forward, sideways, turn (up to 2.1 m/s) |
| `/scan` | `sensor_msgs/LaserScan` | lidar, all around, 10 times per second |
| `/odom`, `/tf` | `nav_msgs/Odometry` | how far the wheels have turned |
| `/camera/image`, `/camera/depth_image`, `/camera/points` | `sensor_msgs` | front camera with depth |
| `/ptz_camera/image` | `sensor_msgs/Image` | the moving camera. Turn it with `/pan_tilt_controller/commands` |
| `/imu` | `sensor_msgs/Imu` | motion sensor |

<details>
<summary><b>What is in the repository</b></summary>
<br>

| Folder | |
|---|---|
| `src/my_robot` | yours: the six lessons |
| `src/wakebot_description` | the robot: model, sensors, motors |
| `src/wakebot_warehouse` | the warehouses, and the program that builds them from `maps/*.yaml` |
| `src/wakebot_screen` | the live screen of the robot |
| `src/wakebot_sound` | the sound of the Mecanum wheels, calculated while it drives |
| `src/wakebot_window` | the window of the game |
| `cad` | the robot as CAD files, drawing, parts list |
| `docs` | all guides |
</details>

## Can I trust it?

A simulation is only useful when you know what it leaves out. `ros2 run wakebot_warehouse verify` compares the robot with the true positions in Gazebo. The last result:

| Check | Result |
|---|---|
| Wheel odometry: forward, sideways, turning, diagonal | 0.3 to 0.6 % wrong |
| Speed compared with the command | 100 % |
| Position from the lidar, at 7 places | 1.9 cm wrong, worst 3.9 cm |
| Box labels read by the camera | 33 read, 0 wrong |

What is simplified, and what is missing, stands in [What is real, and what is not](docs/how-it-works.md). Please read it before you trust a result.

## Which computer?

| | Minimum | Good |
|---|---|---|
| System | Linux, 64 bit, for example Ubuntu 22.04 or 24.04. WSL 2 on Windows is not tested yet | the same |
| Memory | 8 GB | 16 GB |
| Graphics | OpenGL 3.3 | NVIDIA, 4 GB or more |
| Disk | 8 GB free | 8 GB free |

Without a real graphics card it starts with simple graphics by itself. On laptops with two graphics cards it takes the NVIDIA one.

<details>
<summary><b>How fast is it?</b></summary>
<br>

Measured on a computer with two processor cores and **no graphics card**, without the window, while the robot drives by itself. 100 % is real time:

| | low | balanced | high |
|---|---|---|---|
| easy | 58 % | 19 % | 12 % |
| medium | 52 % | 19 % | 10 % |
| hard | 43 % | 15 % | 9 % |

We have no result with a graphics card yet, so the numbers for memory and graphics above are estimates. `ros2 run wakebot_warehouse benchmark` measures your computer in 3 minutes. Please [share the result](CONTRIBUTING.md): it helps others to choose.
</details>

## Documentation

| Start | Build | Look up |
|---|---|---|
| [Your first hour with ROS 2](docs/first-steps.md) | [Make your own warehouse](docs/make-a-map.md) | [Topics, options, files](docs/reference.md) |
| [Six lessons](docs/lessons.md) | [Bring your own robot](docs/own-robot.md) | [Troubleshooting](docs/troubleshooting.md) |
| [What is real, and what is not](docs/how-it-works.md) | [CAD files and sizes of the robot](cad/README.md) | [What changed](CHANGELOG.md) |

## Ideas for the next versions

- [ ] A robot arm with MoveIt 2 that takes boxes from the shelves
- [ ] Lessons for SLAM and Nav2
- [ ] The lessons in C++
- [ ] Somebody builds the real robot
- [ ] Results from many different computers
- [ ] The first steps in more languages

Do you want to build one of them? Open an issue, and we plan it together.

## Contribute

You don't need to be an expert. Tell us where you got stuck in the first ten minutes, share a warehouse, or translate a page: [how to contribute](CONTRIBUTING.md).

If this project helps you to learn, **give it a star**. Then other learners find it too.

## License and thanks

The code, the 3D models, the pictures and the sounds were made for this project. They are free to use, also in your own products, under [Apache 2.0](LICENSE). To use it in a paper or a course, see [CITATION.cff](CITATION.cff).

It stands on the work of [ROS 2](https://www.ros.org), [Gazebo](https://gazebosim.org), [Nav2](https://nav2.org), [SLAM Toolbox](https://github.com/SteveMacenski/slam_toolbox), [RoboStack](https://robostack.github.io), [OpenCV](https://opencv.org) and the [Inter](https://github.com/rsms/inter) font. [All credits](docs/credits.md)

<sub>This is a simulation for learning. Before you use code or parts from here on a real robot, have someone qualified check it.</sub>
