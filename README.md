<img src="docs/media/banner.jpg" alt="Wakebot Warehouse: a Mecanum wheel robot for ROS 2 and Gazebo" width="100%">

# Wakebot Warehouse

A Mecanum wheel robot in a Gazebo warehouse, for ROS 2.

[![ROS 2 Jazzy](https://img.shields.io/badge/ROS_2-Jazzy-22314E?logo=ros&logoColor=white)](https://docs.ros.org/en/jazzy/)
[![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-F58113)](https://gazebosim.org/docs/harmonic/)
[![tests](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml/badge.svg)](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-4C7A4C)](LICENSE)

[Start](#start) · [Ideas to try](#ideas-to-try) · [Algorithms](#algorithms) · [Robot and CAD](#robot) · [Equations](#mecanum-equations) · [Warehouses](#warehouses) · [Help](docs/troubleshooting.md)

## Goal

Robot hardware is expensive, so test it in simulation first. Here you get a Mecanum robot with a depth camera and lidar, its CAD files and three warehouses, all in one free project.

## What it can do

| Drive sideways (Mecanum wheels) | Find its own way (Nav2) |
|---|---|
| ![The robot slides to both sides and turns on the spot](docs/media/sideways.gif) | ![Gazebo and RViz 2: the robot drives around two boxes into an aisle](docs/media/nav2.gif) |
| **Make a map (SLAM)** | **Drive around boxes (lidar)** |
| ![Gazebo and RViz 2: the map grows while the robot drives](docs/media/slam.gif) | ![The robot slides around two boxes on the road](docs/media/obstacles.gif) |
| **Follow a line (OpenCV)** | **Read box labels (AprilTag)** |
| ![Gazebo, the camera picture and the mask that OpenCV makes from it](docs/media/line.gif) | ![The labels that OpenCV finds in the camera picture](docs/media/labels.gif) |

Recorded in Gazebo and RViz 2. Some clips are sped up. Click on one to see it bigger.

## Start

You need Linux, for example Ubuntu 22.04 or 24.04. You don't have to install ROS 2 first.

```bash
git clone https://github.com/taravit5000/wakebot_warehouse.git
cd wakebot_warehouse
source setup.bash        # the first time it downloads ROS 2 Jazzy and Gazebo (1.3 GB)
colcon build
source install/setup.bash
ros2 launch wakebot_warehouse easy.launch.py
```

To drive with the keyboard, open a second terminal:

```bash
cd wakebot_warehouse
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

`i` drives forward, `j` and `l` turn, `Shift` + `J` or `L` slides sideways.

Then add one of these to the launch command:

| Add | What happens |
|---|---|
| `nav:=true` | click a goal on the map in RViz 2, and the robot drives there |
| `slam:=true` | drive around, and the robot makes the map |
| `game:=true` | missions with a clock |

[All options](docs/reference.md#start-a-warehouse) · [Something wrong?](docs/troubleshooting.md)

## Ideas to try

Six programs are started for you in [`src/my_robot`](src/my_robot/my_robot). Finish them, change them, or write your own.

| Idea | Uses | File |
|---|---|---|
| [Drive to a place](docs/ideas.md#1-drive-to-a-place) | publisher | `drive_to_place.py` |
| [Stop at the exact point](docs/ideas.md#2-stop-at-the-exact-point) | subscriber, P controller | `stop_at_point.py` |
| [Drive around boxes](docs/ideas.md#3-drive-around-boxes) | lidar | `avoid_boxes.py` |
| [Follow the blue line](docs/ideas.md#4-follow-the-blue-line) | camera, OpenCV, PD controller | `follow_line.py` |
| [Wait for an order](docs/ideas.md#5-wait-for-an-order) | service, parameter, launch file | `wait_for_order.py` |
| [Do a whole job](docs/ideas.md#6-do-a-whole-job) | state machine | `full_job.py` |

More ideas: compare A* with Dijkstra, make Nav2 drive faster, let the robot explore the map alone, or find the boxes with YOLO. Have a better one? [Tell me](https://github.com/taravit5000/wakebot_warehouse/issues/new/choose).

New to ROS 2? Start with [your first hour](docs/first-steps.md).

## Algorithms

| Ready to use | Not here yet |
|---|---|
| SLAM | Kalman filter (EKF) |
| AMCL particle filter | PID, LQR, MPC |
| Costmap | RRT*, D* Lite |
| A*, Dijkstra, Theta*, Smac 2D | Frontier exploration |
| MPPI controller | Object detection (YOLO) |
| AprilTag detection | Reinforcement learning |

[How to start each one](docs/algorithms.md)

## Robot

<img src="docs/media/robot.jpg" alt="The robot" width="49%"> <img src="docs/media/robot_exploded.png" alt="The main parts of the robot, pulled apart" width="49%">

| Size | Weight | Top speed | Sensors |
|---|---|---|---|
| 388 x 376 x 177 mm | 7.1 kg | 2.1 m/s | lidar, depth camera, moving camera, IMU |

<img src="docs/media/urdf.gif" alt="The URDF of the robot in RViz 2, with the wheels and the camera moving" width="100%">

The URDF in RViz 2. To open it yourself: `ros2 launch wakebot_description display.launch.py`

[URDF](src/wakebot_description/urdf/wakebot.urdf.xacro) · [CAD files](cad) · [Turn it in 3D](cad/wakebot.stl) · [Parts list](cad/parts_list.csv) · [ROS topics](docs/reference.md#topics)

<details>
<summary><b>Drawing with sizes</b></summary>
<br>

![Drawing of the robot with dimensions in mm](docs/media/robot_drawing.png)

</details>

The robot only exists in simulation so far. Before you build it, have someone qualified check the design, and read [these notes](cad/README.md#before-you-build-it).

## Mecanum equations

From robot speed to the speed of each wheel (front left, front right, rear left, rear right):

```math
\begin{aligned}
\omega_{fl} &= \frac{1}{r}\,\big(v_x - v_y - (l_x + l_y)\,\omega_z\big) \\
\omega_{fr} &= \frac{1}{r}\,\big(v_x + v_y + (l_x + l_y)\,\omega_z\big) \\
\omega_{rl} &= \frac{1}{r}\,\big(v_x + v_y - (l_x + l_y)\,\omega_z\big) \\
\omega_{rr} &= \frac{1}{r}\,\big(v_x - v_y + (l_x + l_y)\,\omega_z\big)
\end{aligned}
```

Here $r = 0.04$ m, $l_x = 0.10$ m and $l_y = 0.13$ m. [Where they come from, the other direction, and the matrix form](docs/mecanum.md)

## Warehouses

| Easy | Medium | Hard |
|---|---|---|
| ![easy](docs/media/easy_small.jpg) | ![medium](docs/media/medium_small.jpg) | ![hard](docs/media/hard_small.jpg) |
| `easy.launch.py` | `medium.launch.py` | `hard.launch.py` |

Each one is made from one settings file, so you can [make your own](docs/make-a-map.md).

## More

- [Use your own robot](docs/own-robot.md)
- [What is real, and what is simplified](docs/how-it-works.md)
- [Help with this project](docs/CONTRIBUTING.md)

**Next:** a robot arm with MoveIt 2, example programs for Nav2 and SLAM, and building the real robot.

## Where the ideas come from

| From | In this project |
|---|---|
| Robotics | SLAM, Nav2, cameras and lidar |
| Mechanics | the wheel equations and the CAD model |
| Industrial engineering | marked roads, shelves, work areas and box labels |
| Robot competitions such as ABU Robocon and FTC | Mecanum wheels and missions with a clock |

## Who made this

I'm [Taravit](https://github.com/taravit5000), and I made this project with [Claude](https://claude.ai), the AI assistant from Anthropic. I came up with the idea, decided what the robot and the warehouses should be like, and tried it out on my own PC.

Free to use under [Apache 2.0](LICENSE). [Credits](docs/credits.md)
