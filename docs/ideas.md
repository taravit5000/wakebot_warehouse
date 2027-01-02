# Ideas to try

The warehouse and the robot work, but nothing drives the robot yet. Here are six ideas for programs that do. I started each one for you in the package `src/my_robot`. Finish them, change them, or delete them and write your own.

In every file, look for `YOUR CODE`. There are three or four such places, often only one line each. Pick the idea you like, you don't have to start with the first one.

## Before you start

One time:

```bash
cd ~/wakebot_warehouse
source install/setup.bash
colcon build --symlink-install --packages-select my_robot
```

With `--symlink-install` you don't need to build again after every change. Save the file, and run it.

You need two terminals, both after `source install/setup.bash`:

| Terminal 1 | Terminal 2 |
|---|---|
| `ros2 launch wakebot_warehouse easy.launch.py` | `ros2 run my_robot drive_to_place` |

Start the warehouse again (Ctrl+C, then the same command) when the robot should stand at its charger again.

**Stuck?** First look what really happens: `ros2 topic list`, `ros2 topic echo /cmd_vel`, `ros2 node info /stop_at_point`. Then open the hints. They are closed, in case you want to try first.

## 1. Drive to a place

Uses a publisher.

File: `src/my_robot/my_robot/drive_to_place.py`. The robot drives to RECEIVING: 2.35 m ahead, then 2.15 m to the left.

A ROS 2 program is a **node**. Nodes talk over **topics**. Who sends is a **publisher**. The wheels listen to the topic `/cmd_vel`, and the messages there have the type `TwistStamped`: a speed in m/s, with a time stamp.

Look at the type, it tells you the names of the fields:

```bash
ros2 interface show geometry_msgs/msg/TwistStamped
```

1. Make the publisher.
2. Fill the message and send it.
3. Write the steps. Way = time x speed, so 4 seconds with 0.5 m/s are 2 m.

<details><summary>Hint for 1</summary>

Every node has the function `self.create_publisher(TYPE, "topic", QUEUE)`. The queue says how many messages wait when the line is busy. 10 is usual.
</details>

<details><summary>Hint for 2</summary>

`message.twist.linear.x = forward`, and the same for `y` and `left`. Then your publisher has the function `publish(message)`.
</details>

<details><summary>Hint for 3</summary>

Two lines. First forward with speed 0.5: 2.35 / 0.5 = 4.7 seconds. Then to the left.
</details>

**It works when** the robot stands inside the blue field of RECEIVING.

**Go further:** drive a square without turning. Then a circle (you need `twist.angular.z`).

Where exactly did it stop? Run it three times. Counting seconds is not very exact, and when a wheel slips, the robot does not notice. The next idea fixes that.

## 2. Stop at the exact point

Uses a subscriber and a P controller.

File: `stop_at_point.py`. The same way, but now the robot knows where it is.

Who listens is a **subscriber**. The topic `/odom` tells how far the wheels have turned: the **odometry**. Every time when a message comes, ROS 2 calls your function. Such a function is a **callback**.

```bash
ros2 topic echo /odom --field pose.pose.position
```

The robot drives with a **P controller**: speed = KP x missing way. Far away it is fast, near the target slow.

1. Make the subscription.
2. Calculate what is missing.
3. Calculate the speed.

<details><summary>Hint for 1</summary>

`self.create_subscription(Odometry, "odom", self.on_odom, 10)`. Write `self.on_odom` without brackets: you give the function to ROS 2, you don't call it.
</details>

<details><summary>Hint for 2</summary>

Target minus position, one time for x (ahead) and one time for y (left).
</details>

<details><summary>Hint for 3</summary>

`limit(KP * ahead)`, and the same for the side.
</details>

**It works when** the terminal says "Target 2 reached", and the robot stands within 3 cm.

**Go further:** try KP = 0.3, 1.5, 5 and 15. Which one is slow? When does the robot shake? Plot it while it drives: `ros2 run rqt_plot rqt_plot /odom/pose/pose/position/x`

## 3. Drive around boxes

Uses the lidar.

File: `avoid_boxes.py`. Two big boxes stand on the road. The robot drives around them.

```bash
ros2 run wakebot_warehouse add_box L 3 0
ros2 run wakebot_warehouse add_box L 5 0.2
```

A **lidar** measures the distance in every direction. The message `LaserScan` has a long list `ranges`, and number i belongs to the angle `angle_min + i * angle_increment`. To work with it, you turn every angle and distance into a point.

1. From angle and distance to a point.
2. The free way in front of the robot.
3. What to do when something is near.

<details><summary>Hint for 1</summary>

Ahead is `distance * math.cos(angle)`. To the left is the same with `math.sin`.
</details>

<details><summary>Hint for 2</summary>

Go through all points. Keep those with `ahead > 0` and `abs(left) < HALF`. Take the smallest `ahead`. When there is none, the way is free: take a big number. `min(..., default=99.0)` does all of that.
</details>

<details><summary>Hint for 3</summary>

When `self.side` is 0, choose: `self.room(points, 1)` tells how much room is at the left, `self.room(points, -1)` at the right. Then return a slow speed forward (0 when `free` is less than 0.45) and `0.35 * self.side` to the side.
</details>

**It works when** the robot is at the 8 m mark, and both boxes still stand in their place.

**Go further:** add a third box. Then open `medium.launch.py`: there, carts drive on the road.

## 4. Follow the blue line

Uses the camera, OpenCV and a PD controller.

File: `follow_line.py`. The robot follows the blue line to the end of the road.

See what the robot sees:

```bash
ros2 run rqt_image_view rqt_image_view /camera/image
```

A picture is a table of numbers. **OpenCV** finds the blue ones. The steering is a **PD controller**: P turns to the line, D stops the robot from swinging left and right.

1. Find the blue points.
2. Calculate the error: how far is the line from the middle?
3. Calculate the turn with KP and KD.

<details><summary>Hint for 1</summary>

`cv2.inRange(hsv, (100, 150, 40), (118, 255, 255))`. In HSV, the first number is the colour tone. So blue stays blue, in light and in shade.
</details>

<details><summary>Hint for 2</summary>

`line / message.width` goes from 0 (left) to 1 (right). You need a number that goes from 1 to -1.
</details>

<details><summary>Hint for 3</summary>

`KP * error + KD * (error - self.last_error) / dt`
</details>

**It works when** the robot drives the whole road, 14 m, and says "The line ends here".

**Go further:** set KD to 0 and make SPEED 1.0. What happens? Then find numbers that work at 1.5 m/s. And then: turn into aisle A. At a fork, the blue gets wider on one side.

## 5. Wait for an order

Uses a service, a parameter and a launch file.

Files: `wait_for_order.py` and `launch/my_robot.launch.py`. The robot waits until you call it.

A topic is like a radio. A **service** is like a phone call: one question, one answer. A **parameter** is a number that you can change from outside, while the program runs. A **launch file** starts many programs with one command.

1. Declare the parameter.
2. Make the service.
3. Answer the call.
4. Write the line in the launch file. Then build one time more, because the launch folder has changed.

```bash
ros2 launch my_robot my_robot.launch.py
ros2 service call /go std_srvs/srv/Trigger          # in a third terminal
ros2 param set /wait_for_order speed 1.5                  # while it drives
```

<details><summary>Hint for 1 and 2</summary>

`self.declare_parameter("speed", 0.5)` and `self.create_service(Trigger, "go", self.on_go)`
</details>

<details><summary>Hint for 3</summary>

An empty list counts as False. So `if self.todo:` means: there is still something to do.
</details>

<details><summary>Hint for 4</summary>

`Node(package="my_robot", executable="wait_for_order", output="screen", parameters=[{"speed": 0.8}])`
</details>

**It works when** the robot drives to RECEIVING and back to the charger, and says that it is busy when you call it a second time.

**Go further:** a second service `stop`. Then a service that takes the name of a place. For that you make your own service type.

## 6. Do a whole job

Uses a state machine.

File: `full_job.py`. Now the robot does a whole job: RECEIVING, then PACKING, then SHIPPING. Here the warehouse plays referee. With `keys:=code`, nobody can drive except your program:

```bash
ros2 launch wakebot_warehouse easy.launch.py game:=true keys:=code mission:=3
```

A robot with a job has **states**: what am I doing now? And rules: when does the state change?

```
WAIT  -->  ROAD  -->  ENTER  -->  LEAVE  --> back to ROAD
```

1. Read the message of the referee.
2. The rules: when does the state change?
3. Where to drive in every state.

<details><summary>Hint for 1</summary>

`game = json.loads(message.data)`, and then `game["goal"]` and `game["state"]`.
</details>

<details><summary>Hint for 2</summary>

One `if` for every arrow in the picture, for example:
`if self.state == "ROAD" and abs(along - x) < 0.05: return "ENTER"`
</details>

<details><summary>Hint for 3</summary>

In ENTER it is `along, inside`. In LEAVE the robot goes straight back: `self.position.x, 0.0`
</details>

**It works when** the note in the window says "Done". Can your robot do it in less than 30 seconds?

**Go further:** put a box on the road and use your code from `avoid_boxes`. Then use the camera from `follow_line` instead of the odometry. Then the medium warehouse. Now it is a real robot program.

## More ideas

- Let Nav2 and SLAM do the work: [let it plan](first-steps.md#4-let-it-plan-10-minutes)
- Compare A*, Dijkstra, Theta* and Smac 2D: [change one setting](algorithms.md#change-one-setting)
- Write something that is not here yet, for example a Kalman filter, RRT* or frontier exploration: [the list](algorithms.md#ideas-to-write-yourself)
- [Build your own warehouse](make-a-map.md), or [use your own robot](own-robot.md)

Do you have a better idea? [Tell me](https://github.com/taravit5000/wakebot_warehouse/issues/new/choose).
