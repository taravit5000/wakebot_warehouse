# Your first hour with ROS 2

You need Wakebot Warehouse ([start here](../README.md#quick-start)) and two terminals. Nothing can break: if something goes wrong, press Ctrl+C in the first terminal and start again.

Every command here is a normal ROS 2 command. You use the same ones later with every other robot.

In every new terminal, first go to the `wakebot_warehouse` folder and load the workspace:

```bash
source install/setup.bash
```

## 1. Start and drive (10 minutes)

```bash
ros2 launch wakebot_warehouse easy.launch.py
```

`ros2 launch` starts many programs together: Gazebo, the robot, its sensors. You see the normal Gazebo window. Drag with the mouse to move the view, Shift + drag to turn it, and use the wheel to come closer.

The robot does nothing. It waits for commands. In a second terminal:

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

Click on this terminal, and hold **i**. The robot drives forward. **j** and **l** turn, **,** goes back. This robot has Mecanum wheels, so with **Shift + J** and **Shift + L** it slides to the side. **q** makes it faster, **z** slower. Ctrl+C stops the program.

## 2. Look inside (10 minutes)

Keep the warehouse open. In a second terminal:

```bash
ros2 topic list
```

You see the **topics**: the channels on which the parts of the robot talk to each other. Is the list very short? Type it again: the first time, ROS 2 is still looking around. Now listen to one topic, and drive a little:

```bash
ros2 topic echo /odom --field pose.pose.position
```

Stop it with Ctrl+C. Now move the robot from here:

```bash
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/TwistStamped "{twist: {linear: {x: 0.2}}}"
```

This is what every robot program does: read some topics, think, and send `/cmd_vel`.

To see all programs and topics as a picture: `ros2 run rqt_graph rqt_graph`

## 3. Your first program (20 minutes)

Now your own code drives. The package `my_robot` in the folder `src` is yours. Open `src/my_robot/my_robot/lesson_1.py` in an editor, look for `YOUR CODE`, and write the three missing parts. [Lesson 1](lessons.md#lesson-1-a-publisher) explains every one.

```bash
colcon build --symlink-install --packages-select my_robot
ros2 run my_robot lesson_1
```

`ros2 run` starts one program from one package. With `--symlink-install` you build only one time: after that, save your file and run it again.

## 4. Let it plan (10 minutes)

Close the warehouse with Ctrl+C in its terminal, then:

```bash
ros2 launch wakebot_warehouse easy.launch.py nav:=true
```

In RViz, click **Nav2 Goal**, then click and drag on the map. The robot finds the way by itself.

Nav2 is a big ROS 2 package that finds ways. It sends `/cmd_vel`, the same as your program.

## 5. Your own package (10 minutes)

```bash
cd src
ros2 pkg create --build-type ament_python --license Apache-2.0 --node-name my_node my_package
cd ..
colcon build
source install/setup.bash
ros2 run my_package my_node
```

It says hello. Everything in it is yours. The official [ROS 2 tutorials](https://docs.ros.org/en/jazzy/Tutorials.html) explain what these commands do, and you can follow them here: `turtlesim` and the demo programs came with `setup.bash`.

## What next?

| You want to learn | Try this |
|---|---|
| ROS 2 in Python, step by step | The [six lessons](lessons.md) |
| Control | Make your line follower of lesson 4 faster without losing the line |
| Vision | Every box has an AprilTag. Find a box of group C with OpenCV: [how big the labels are](boxes.md) |
| Grippers and arms | Design two fingers for box M: [sizes and grip force](boxes.md) |
| Navigation | `ros2 launch wakebot_warehouse medium.launch.py nav:=true`: a closed aisle, and carts in the way |
| Mapping | `ros2 launch wakebot_warehouse easy.launch.py slam:=true`: drive around, and the map grows in RViz |
| Planning | In which order should the robot visit six shelves? |
| A test for your code | `game:=true keys:=code`: [missions with a clock](reference.md#the-game) |
