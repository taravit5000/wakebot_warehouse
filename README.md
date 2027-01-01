<img src="docs/media/banner.jpg" alt="The robot in the warehouse" width="100%">

# Wakebot Warehouse

[![ROS 2 Jazzy](https://img.shields.io/badge/ROS_2-Jazzy-22314E?logo=ros&logoColor=white)](https://docs.ros.org/en/jazzy/)
[![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-F58113)](https://gazebosim.org/docs/harmonic/)
[![tests](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml/badge.svg)](https://github.com/taravit5000/wakebot_warehouse/actions/workflows/test.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-4C7A4C)](LICENSE)

A warehouse for Gazebo and a Mecanum wheel robot to drive around in it. I made it for learning ROS 2.

<img src="docs/media/obstacles.gif" alt="The robot drives around two boxes, with its camera picture and lidar points next to it" width="100%">

That's lesson 3 when it's finished: the robot uses its lidar to get around the boxes. On the right you see its front camera and the lidar scan.

I wanted to learn ROS 2 on something more advanced than a TurtleBot, so this robot can also drive sideways, and it has a lidar, a depth camera and a second camera that pans and tilts. The warehouse has shelves, pallets, lines on the floor and boxes with AprilTag labels.

When you start it, the robot just stands there. You get a normal Gazebo window and the usual topics, and the node that drives the robot is yours to write. If you'd like some guidance, there are six lessons. Nav2 and SLAM Toolbox are set up too.

## Goal

I want anyone to be able to learn ROS 2 with a realistic robot, without buying one. You clone the project, write your own code, and see the robot do it in a warehouse.

I also hope that other people build on it, with new warehouses, new lessons, and one day the real robot.

## Install

You need 64-bit Linux and about 8 GB of disk space.

```bash
git clone https://github.com/taravit5000/wakebot_warehouse.git
cd wakebot_warehouse
source setup.bash
colcon build
source install/setup.bash
ros2 launch wakebot_warehouse easy.launch.py
```

`setup.bash` downloads ROS 2 Jazzy and Gazebo into the project folder, about 1.3 GB the first time. It uses [Pixi](https://pixi.sh) for that. If you don't have Pixi, it prints the line that installs it. Your own ROS stays as it is, so this also works on a PC with Ubuntu 22.04 and Humble.

Already have Jazzy on Ubuntu 24.04? Then skip `setup.bash` and [build it with that](docs/reference.md#with-your-installed-ros-2-jazzy).

To drive around with the keyboard, open a second terminal in the same folder:

```bash
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

`i` is forward, `j` and `l` turn. Hold Shift and press `J` or `L` to slide sideways.

It should look like this:

![Gazebo with the warehouse, the robot and its camera picture](docs/media/window.jpg)

If it doesn't, have a look at [troubleshooting](docs/troubleshooting.md).

## Lessons

They are in [`src/my_robot`](src/my_robot). Each one is a small ROS 2 node that already runs, but the interesting part is missing:

```python
def decide(self, points, free):
    """Returns the speed forward and to the left."""
    # YOUR CODE 3: what to do when something is in the way, nearer than 1 metre.
    # Choose a side, slide there, and drive slowly forward until the way is free again.
```

1. [Publisher](docs/lessons.md#lesson-1-a-publisher): drive to the receiving area
2. [Subscriber](docs/lessons.md#lesson-2-a-subscriber): read the odometry and stop within 3 cm of a point
3. [Lidar](docs/lessons.md#lesson-3-the-lidar): get around boxes
4. [Camera](docs/lessons.md#lesson-4-the-camera): follow the blue line with OpenCV and a PD controller
5. [Service, parameter and launch file](docs/lessons.md#lesson-5-a-service-a-parameter-and-a-launch-file): make the robot wait for an order
6. [State machine](docs/lessons.md#lesson-6-a-state-machine): use all of it to do one complete job

There are hints, but the solutions are not in the repo. If ROS 2 is completely new to you, do [this page](docs/first-steps.md) first. It takes about an hour.

<img src="docs/media/line.gif" alt="The robot follows the blue line" width="49%"> <img src="docs/media/sensors.png" alt="Front camera, depth picture, lidar and box labels" width="49%">

Lesson 4 on the left. On the right, what the sensors send: colour, depth, lidar and the box labels.

## The robot

<img src="docs/media/robot.jpg" alt="The robot" width="49%"> <img src="docs/media/robot_exploded.png" alt="The main parts of the robot, pulled apart" width="49%">

It is 388 x 376 x 177 mm, weighs 7.1 kg with the battery, and does 2.1 m/s in the simulation. On board:

- four 80 mm Mecanum wheels with encoders
- a 360 degree lidar with 12 m range
- a front camera with colour and depth
- a camera on a pan and tilt mount
- an IMU
- a 7 inch screen that shows what the robot is doing

![Drawing of the robot with dimensions in mm](docs/media/robot_drawing.png)

The CAD files are in [`cad`](cad). You'll find the whole robot as STEP and STL, the single parts, DXF files for laser cutting and a parts list. GitHub can show [the STL](cad/wakebot.stl) in 3D in your browser.

Nobody has built this robot yet, it only exists in CAD and in Gazebo. If you want to be the first, read [the notes about building it](cad/README.md#before-you-build-it) and have someone qualified check the design, the wiring and the battery.

### The Mecanum equations

The rollers sit at 45°, and that is why the robot can move in any direction without steering. To get the four wheel speeds from the speed of the robot:

```math
\begin{aligned}
\omega_{fl} &= \frac{1}{r}\,\big(v_x - v_y - (l_x + l_y)\,\omega_z\big) \\
\omega_{fr} &= \frac{1}{r}\,\big(v_x + v_y + (l_x + l_y)\,\omega_z\big) \\
\omega_{rl} &= \frac{1}{r}\,\big(v_x + v_y - (l_x + l_y)\,\omega_z\big) \\
\omega_{rr} &= \frac{1}{r}\,\big(v_x - v_y + (l_x + l_y)\,\omega_z\big)
\end{aligned}
```

And back, from the wheel speeds to the speed of the robot:

```math
\begin{aligned}
v_x &= \frac{r}{4}\,(\omega_{fl} + \omega_{fr} + \omega_{rl} + \omega_{rr}) \\
v_y &= \frac{r}{4}\,(-\omega_{fl} + \omega_{fr} + \omega_{rl} - \omega_{rr}) \\
\omega_z &= \frac{r}{4\,(l_x + l_y)}\,(-\omega_{fl} + \omega_{fr} - \omega_{rl} + \omega_{rr})
\end{aligned}
```

$v_x$ is forward, $v_y$ is to the left and $\omega_z$ is turning to the left. The wheels are front left, front right, rear left and rear right. On this robot $r = 0.04$ m, $l_x = 0.10$ m and $l_y = 0.13$ m. Where the equations come from, odometry and the speed limit are in [docs/mecanum.md](docs/mecanum.md).

## Warehouses

| `easy.launch.py` | `medium.launch.py` | `hard.launch.py` |
|---|---|---|
| ![easy](docs/media/easy_small.jpg) | ![medium](docs/media/medium_small.jpg) | ![hard](docs/media/hard_small.jpg) |
| 2 aisles, a clear blue line, loose boxes in the testing area | 4 aisles, one is closed. Two moving carts and a ramp | 6 long aisles at night, a worn line, more carts |

Each warehouse is built from one YAML file, so you can [make your own](docs/make-a-map.md).

A few things you can add to the launch command:

```bash
ros2 launch wakebot_warehouse medium.launch.py nav:=true            # Nav2 and RViz, click on the map to send the robot
ros2 launch wakebot_warehouse medium.launch.py slam:=true           # make the map yourself while you drive
ros2 launch wakebot_warehouse easy.launch.py rviz:=true             # see the lidar and the cameras in RViz
ros2 launch wakebot_warehouse easy.launch.py game:=true             # missions with a clock
ros2 launch wakebot_warehouse easy.launch.py spawn_robot:=false     # without the robot, if you have your own
```

All other options are in the [reference](docs/reference.md). To use a different robot, see [own-robot.md](docs/own-robot.md).

## Topics

| Topic | Type | |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/TwistStamped` or `Twist` | speed forward, sideways and turning |
| `/scan` | `sensor_msgs/LaserScan` | lidar, 10 Hz |
| `/odom`, `/tf` | `nav_msgs/Odometry` | wheel odometry |
| `/camera/image`, `/camera/depth_image`, `/camera/points` | `sensor_msgs` | front camera |
| `/ptz_camera/image` | `sensor_msgs/Image` | pan and tilt camera, moved with `/pan_tilt_controller/commands` |
| `/imu` | `sensor_msgs/Imu` | IMU |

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

## How close is it to a real robot?

`ros2 run wakebot_warehouse verify` drives the robot around and compares it with the true position from Gazebo. In the last run the wheel odometry was 0.3 to 0.6 % off, the position from the lidar was 1.9 cm off (3.9 cm in the worst place), and the camera read 33 box labels without a mistake.

The wheels, the sensors and the floor are still simplified. [how-it-works.md](docs/how-it-works.md) says where.

## Speed

8 GB of memory and OpenGL 3.3 are enough to run it, but a graphics card makes a big difference. Without one, on 2 CPU cores and with the window closed, the easy warehouse runs at 58 % of real time with low graphics and 12 % with high graphics. There are no numbers from a PC with a graphics card yet. If you have one, please run `ros2 run wakebot_warehouse benchmark` (3 minutes) and post the result in an issue.

## Still to do

- a robot arm with MoveIt 2, to take boxes from the shelves
- lessons for SLAM and Nav2
- the lessons in C++
- translations of the first steps
- building the real robot

If you want to work on one of these, open an issue so that two people don't do the same thing.

## Contributing

Bug reports, maps, lessons and translations are all welcome, [here is how](CONTRIBUTING.md). If something confused you in the first ten minutes, please write an issue about that too. And if you like the project, a star helps other people to find it.

## Who made this

I'm [Taravit](https://github.com/taravit5000), and I made this project with [Claude](https://claude.ai), the AI assistant from Anthropic. I came up with the idea, decided what the robot and the warehouses should be like, and tried it out on my own PC.

## License

[Apache 2.0](LICENSE) for the code, the models, the pictures and the sounds. Everything this project builds on is listed in the [credits](docs/credits.md). If you need to cite it, use [CITATION.cff](CITATION.cff).
