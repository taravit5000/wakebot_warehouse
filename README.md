<img src="docs/media/banner.jpg" alt="The robot in the warehouse" width="100%">

# Wakebot Warehouse

[![ROS 2 Jazzy](https://img.shields.io/badge/ROS_2-Jazzy-22314E?logo=ros&logoColor=white)](https://docs.ros.org/en/jazzy/)
[![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-F58113)](https://gazebosim.org/docs/harmonic/)
[![tests](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml/badge.svg)](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-4C7A4C)](LICENSE)

Learn ROS 2 with a Mecanum robot in a Gazebo warehouse. You write the code, and the robot drives.

<img src="docs/media/obstacles.gif" alt="The robot drives around two boxes, with its camera picture and lidar points next to it" width="100%">

## Goal

I want anyone to be able to learn ROS 2 with a realistic robot, without buying one.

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

## Lessons

<img src="docs/media/line.gif" alt="The robot follows the blue line" width="49%"> <img src="docs/media/sensors.png" alt="Front camera, depth picture, lidar and box labels" width="49%">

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

[CAD files](cad) · [Turn it in 3D](cad/wakebot.stl) · [Parts list](cad/parts_list.csv) · [ROS topics](docs/reference.md#topics)

<details>
<summary><b>Drawing with sizes</b></summary>
<br>

![Drawing of the robot with dimensions in mm](docs/media/robot_drawing.png)

</details>

<details>
<summary><b>Mecanum equations</b></summary>
<br>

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

</details>

Nobody has built this robot for real yet. Have someone qualified check the design first, and read [these notes](cad/README.md#before-you-build-it).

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

## Who made this

I'm [Taravit](https://github.com/taravit5000), and I made this project with [Claude](https://claude.ai), the AI assistant from Anthropic. I came up with the idea, decided what the robot and the warehouses should be like, and tried it out on my own PC.

Free to use under [Apache 2.0](LICENSE). [Credits](docs/credits.md)
