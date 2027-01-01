# wakebot_description

Wakebot, the robot of the warehouse: URDF, 3D shapes and Gazebo setup. Four Mecanum wheels, a lidar, two cameras and a screen. Tested on ROS 2 Jazzy with Gazebo Harmonic.

## Start

```bash
ros2 launch wakebot_description display.launch.py    # look at it in RViz, with sliders
ros2 launch wakebot_description sim.launch.py        # drive it in Gazebo, on an empty floor
```

Drive it from a second terminal, with the keyboard:

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

Or with a message. This one goes forward and to the left:

```bash
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/TwistStamped "{twist: {linear: {x: 0.2, y: 0.2}}}"
```

The robot stops 0.4 seconds after the messages stop. Point the camera (pan, tilt in radians):

```bash
ros2 topic pub -1 /pan_tilt_controller/commands std_msgs/msg/Float64MultiArray "{data: [0.8, 0.5]}"
```

`drive` in this package stands between `/cmd_vel` and the wheel controller. It limits the speed, changes it gently, and understands `TwistStamped` and `Twist`.

## Joints

| Joint | Type | Range | Motor |
|---|---|---|---|
| wheel_front_left_joint, wheel_front_right_joint, wheel_rear_left_joint, wheel_rear_right_joint | continuous | up to 52.5 rad/s | yes |
| pan_joint | revolute | -1.571 to 1.571 rad | servo |
| tilt_joint | revolute | -0.524 to 1.047 rad, + looks up | servo |
| rocker_joint | revolute | -0.066 to 0.066 rad | no, it tips freely |
| stop_button_joint | prismatic | 0 to 0.004 m | no |

A wheel turning forward is positive on both sides.

## Topics in Gazebo

`/cmd_vel`, `/scan`, `/imu`, `/camera/image`, `/camera/depth_image`, `/camera/points`, `/camera/camera_info`, `/ptz_camera/image`,
`/joint_states`, `/odom`, and `odom` to `base_footprint` on `/tf`.

## Wheel speeds, if you write your own controller

Wheel radius 0.040 m, wheels 0.200 m apart front to back and 0.260 m side to side. Speeds in rad/s:

```
front_left  = (vx - vy - 0.23*wz) / 0.04
front_right = (vx + vy + 0.23*wz) / 0.04
rear_left   = (vx + vy - 0.23*wz) / 0.04
rear_right  = (vx - vy + 0.23*wz) / 0.04
```

## Good to know

- Don't put `robot_description` in this package's name or in its folder path. The Jazzy controller manager then drops the settings file, and no controller starts.
- In Gazebo the rollers are not separate parts. Each wheel is a ball that grips only along its roller direction, so real slipping is not shown.
- Weights are estimates from the CAD. Weigh the real robot and correct them.
- Measure on the real robot: lidar height (0.166 m here) and its zero direction, and all camera positions.
- Pressing the stop button in Gazebo does nothing by itself.
