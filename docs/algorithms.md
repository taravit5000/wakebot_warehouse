# Robotics algorithms on this robot

## Ready to use

These run already. Start them and look at how they work.

| Algorithm | What it does | Try it |
|---|---|---|
| Mecanum kinematics | turns robot speed into four wheel speeds | [equations](mecanum.md) |
| Wheel odometry | estimates the position from the wheels | `ros2 topic echo /odom` |
| SLAM (pose graph, scan matching, loop closing) | makes a map while you drive | `slam:=true` |
| AMCL (particle filter) | finds the robot on a known map | `nav:=true` |
| Costmap (obstacle and inflation layers) | marks where the robot can't go | `nav:=true` |
| A* | plans the path | `nav:=true` |
| MPPI (sampling based model predictive control) | follows the path and avoids new obstacles | `nav:=true` |
| Behavior tree | decides what to do next, also when the robot is stuck | `nav:=true` |
| Collision monitor | slows down before a crash | `nav:=true` |
| AprilTag detection with OpenCV | reads the box labels | `game:=true`, topic `/labels` |

Add the option to the launch command, for example:

```bash
ros2 launch wakebot_warehouse medium.launch.py nav:=true
```

The settings of Nav2 and SLAM are in [`src/wakebot_warehouse/config`](../src/wakebot_warehouse/config).

## Started for you, you finish it

| Algorithm | Idea |
|---|---|
| P controller | [Stop at the exact point](ideas.md#2-stop-at-the-exact-point) |
| Obstacle avoidance with the lidar | [Drive around boxes](ideas.md#3-drive-around-boxes) |
| Colour detection with OpenCV, PD controller | [Follow the blue line](ideas.md#4-follow-the-blue-line) |
| State machine | [Do a whole job](ideas.md#6-do-a-whole-job) |

## Change one setting

Open `src/wakebot_warehouse/config/nav2.yaml`, look for `GridBased`, and try another path planner. Then run `colcon build` and start with `nav:=true`. These four were tested on the easy map, from the charger to aisle A, aisle B and shipping:

| Planner | Setting | Time for one path |
|---|---|---|
| A* (normal) | `plugin: nav2_navfn_planner::NavfnPlanner`, `use_astar: true` | 1 to 3 ms |
| Dijkstra | the same, `use_astar: false` | 3 to 4 ms |
| Smac 2D | `plugin: nav2_smac_planner::SmacPlanner2D` | 9 to 16 ms |
| Theta* | `plugin: nav2_theta_star_planner::ThetaStarPlanner` | 7 to 13 ms |

Nav2 has [more planners and controllers](https://docs.nav2.org/jazzy/configuration_and_development/navigation_plugins/), for example DWB, which also works for robots that drive sideways.

## Ideas to write yourself

Everything you need for these is already on a topic. They are not in the project yet, so this is your chance.

| Algorithm | Needs |
|---|---|
| Extended Kalman filter, to combine wheels and IMU | `/odom`, `/imu` |
| PID, LQR or MPC path tracking | `/odom`, `/cmd_vel` |
| Potential fields, VFH, dynamic window | `/scan`, `/cmd_vel` |
| RRT* or D* Lite path planning | `/map` |
| Frontier exploration, the robot makes the map alone | `/map`, `slam:=true` |
| Visual odometry, 3D mapping | `/camera/image`, `/camera/depth_image` |
| Object detection with a neural network, for example YOLO | `/camera/image` |
| Travelling salesman, the shortest tour through many stops | the stops in `scene.json` |
| Reinforcement learning | `/scan`, `/cmd_vel` |

Did you write one? Please [share it](CONTRIBUTING.md).
