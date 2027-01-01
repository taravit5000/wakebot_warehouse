<img src="docs/media/banner.jpg" alt="Wakebot Warehouse: a Mecanum wheel robot for ROS 2 and Gazebo" width="100%">

# Wakebot Warehouse

A Mecanum wheel robot in a Gazebo warehouse, for learning modern robotics with ROS 2.

[![ROS 2 Jazzy](https://img.shields.io/badge/ROS_2-Jazzy-22314E?logo=ros&logoColor=white)](https://docs.ros.org/en/jazzy/)
[![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-F58113)](https://gazebosim.org/docs/harmonic/)
[![tests](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml/badge.svg)](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-4C7A4C)](LICENSE)

[Start](#start) · [Algorithms](#algorithms) · [Lessons](#lessons) · [Robot and CAD](#robot) · [Equations](#mecanum-equations) · [Warehouses](#warehouses) · [Help](docs/troubleshooting.md)

<img src="docs/media/nav2.gif" alt="The robot drives around two boxes into an aisle. Left: Gazebo. Right: RViz 2 with the costmap, the path and the lidar" width="100%">

Gazebo and RViz 2. The robot drives to an aisle on its own with Nav2, around two boxes that are not on its map. Purple is an obstacle, light blue is too close, green is the path.

## Goal

I want anyone to be able to learn ROS 2 with a realistic robot, without buying one.

## What it can do

| Avoid obstacles with the lidar | Make a map (SLAM) |
|---|---|
| ![Gazebo and RViz 2: the robot slides around boxes](docs/media/obstacles.gif) | ![Gazebo and RViz 2: the map grows while the robot drives](docs/media/slam.gif) |
| **Follow a line (OpenCV)** | **Read box labels (AprilTag)** |
| ![Gazebo, the camera picture and the mask that OpenCV makes from it](docs/media/line.gif) | ![Gazebo and the labels that OpenCV finds in the camera picture](docs/media/labels.gif) |

Click on a picture to see it bigger.

## Start

You need Linux, for example Ubuntu 22.04 or 24.04.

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

`i` drives forward, `j` and `l` turn, `Shift` + `J` or `L` slides sideways. Something wrong? [Troubleshooting](docs/troubleshooting.md)

## Algorithms

| Ready to use | You write it in the lessons | Ideas to add |
|---|---|---|
| SLAM | P and PD controller | Kalman filter (EKF) |
| AMCL particle filter | obstacle avoidance with lidar | PID, LQR, MPC |
| costmap | colour detection with OpenCV | RRT*, D* Lite |
| A*, Dijkstra, Theta*, Smac 2D | state machine | frontier exploration |
| MPPI controller | | object detection (YOLO) |
| AprilTag detection | | reinforcement learning |

[How to start each one](docs/algorithms.md)

## Lessons

| | You learn | The robot |
|---|---|---|
| [1](docs/lessons.md#lesson-1-a-publisher) | publisher | drives to a place |
| [2](docs/lessons.md#lesson-2-a-subscriber) | subscriber | stops at the right point |
| [3](docs/lessons.md#lesson-3-the-lidar) | lidar | drives around boxes |
| [4](docs/lessons.md#lesson-4-the-camera) | camera | follows the blue line |
| [5](docs/lessons.md#lesson-5-a-service-a-parameter-and-a-launch-file) | service, parameter, launch file | waits for your order |
| [6](docs/lessons.md#lesson-6-a-state-machine) | state machine | does a whole job |

New to ROS 2? Start with [your first hour](docs/first-steps.md).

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

From robot speed to wheel speeds (front left, front right, rear left, rear right):

```math
\begin{aligned}
\omega_{fl} &= \frac{1}{r}\,\big(v_x - v_y - (l_x + l_y)\,\omega_z\big) \\
\omega_{fr} &= \frac{1}{r}\,\big(v_x + v_y + (l_x + l_y)\,\omega_z\big) \\
\omega_{rl} &= \frac{1}{r}\,\big(v_x + v_y - (l_x + l_y)\,\omega_z\big) \\
\omega_{rr} &= \frac{1}{r}\,\big(v_x - v_y + (l_x + l_y)\,\omega_z\big)
\end{aligned}
```

From wheel speeds to robot speed:

```math
\begin{aligned}
v_x &= \frac{r}{4}\,(\omega_{fl} + \omega_{fr} + \omega_{rl} + \omega_{rr}) \\
v_y &= \frac{r}{4}\,(-\omega_{fl} + \omega_{fr} + \omega_{rl} - \omega_{rr}) \\
\omega_z &= \frac{r}{4\,(l_x + l_y)}\,(-\omega_{fl} + \omega_{fr} - \omega_{rl} + \omega_{rr})
\end{aligned}
```

Here $r = 0.04$ m, $l_x = 0.10$ m and $l_y = 0.13$ m. [Where they come from](docs/mecanum.md)

## Warehouses

| Easy | Medium | Hard |
|---|---|---|
| ![easy](docs/media/easy_small.jpg) | ![medium](docs/media/medium_small.jpg) | ![hard](docs/media/hard_small.jpg) |
| `easy.launch.py` | `medium.launch.py` | `hard.launch.py` |

Add `nav:=true` to the launch command for Nav2, or `slam:=true` to make the map yourself. [All options](docs/reference.md#start-a-warehouse)

## More

- [Change the environment](docs/make-a-map.md)
- [Use your own robot](docs/own-robot.md)
- [What is real, and what is simplified](docs/how-it-works.md)
- [Help with this project](docs/CONTRIBUTING.md)

**Next:** a robot arm with MoveIt 2, lessons for Nav2 and SLAM, and building the real robot.

## Contributors

- **[Taravit](https://github.com/taravit5000)** — Project creator. I came up with the idea, chose the robot and warehouse designs, and tested the simulation on my PC.
- **[Claude](https://claude.ai)** — AI assistant from Anthropic and [co-author of the README and guides](https://github.com/taravit5000/wakebot_warehouse/commit/18e46cd8b7ebabf72f74c9282ed10e321cbc8286).

Free to use under [Apache 2.0](LICENSE). [Credits](docs/credits.md)
