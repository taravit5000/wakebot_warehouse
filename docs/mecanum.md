# The Mecanum equations

These are the equations this robot drives with. The controller that uses them is [`mecanum_drive_controller`](https://control.ros.org/jazzy/doc/ros2_controllers/mecanum_drive_controller/doc/userdoc.html) from ros2_controllers, with the numbers from [`controllers.yaml`](../src/wakebot_description/config/controllers.yaml).

Directions are the usual ROS ones: $x$ points forward, $y$ to the left, and a positive turn is to the left.

| Symbol | Meaning | This robot |
|---|---|---|
| $v_x,\ v_y$ | speed of the robot, forward and to the left | up to 2.1 and 1.8 m/s |
| $\omega_z$ | turning speed of the robot | up to 3.0 rad/s |
| $\omega_{fl},\ \omega_{fr},\ \omega_{rl},\ \omega_{rr}$ | wheel speeds: front left, front right, rear left, rear right | up to 52.5 rad/s |
| $r$ | wheel radius | 0.04 m |
| $l_x$ | half the wheelbase | 0.10 m |
| $l_y$ | half the track | 0.13 m |
| $k = l_x + l_y$ | | 0.23 m |

## One wheel

Take a wheel at the position $(x_i, y_i)$ on the robot. When the robot moves and turns, the middle of this wheel moves with

```math
v_{ix} = v_x - \omega_z\, y_i \qquad v_{iy} = v_y + \omega_z\, x_i
```

The wheel touches the floor with a roller that sits at 45°. The roller can roll freely in one direction, so nothing holds the wheel there. Along the axis of the roller it can't slide. If $s_i$ is $+1$ or $-1$, depending on which way the rollers lean, this gives

```math
(v_{ix} - r\,\omega_i) + s_i\, v_{iy} = 0
\quad\Rightarrow\quad
\omega_i = \frac{v_{ix} + s_i\, v_{iy}}{r}
```

The front left and rear right wheels have $s_i = -1$, the other two have $s_i = +1$.

## From robot speed to wheel speeds

Put the four wheel positions $(\pm l_x, \pm l_y)$ into that equation, and you get the inverse kinematics:

```math
\begin{aligned}
\omega_{fl} &= \frac{1}{r}\,(v_x - v_y - k\,\omega_z) \\
\omega_{fr} &= \frac{1}{r}\,(v_x + v_y + k\,\omega_z) \\
\omega_{rl} &= \frac{1}{r}\,(v_x + v_y - k\,\omega_z) \\
\omega_{rr} &= \frac{1}{r}\,(v_x - v_y + k\,\omega_z)
\end{aligned}
```

The same as a matrix:

```math
\begin{bmatrix} \omega_{fl} \\ \omega_{fr} \\ \omega_{rl} \\ \omega_{rr} \end{bmatrix}
= \frac{1}{r}
\begin{bmatrix} 1 & -1 & -k \\ 1 & 1 & k \\ 1 & 1 & -k \\ 1 & -1 & k \end{bmatrix}
\begin{bmatrix} v_x \\ v_y \\ \omega_z \end{bmatrix}
```

An example: 0.5 m/s forward, 0.3 m/s to the left, and 1 rad/s to the left.

```math
\omega_{fl} = \frac{0.5 - 0.3 - 0.23 \cdot 1}{0.04} = -0.75\ \text{rad/s}
\qquad
\omega_{fr} = \frac{0.5 + 0.3 + 0.23 \cdot 1}{0.04} = 25.75\ \text{rad/s}
```

The rear wheels turn with 14.25 and 10.75 rad/s. So the front left wheel nearly stands still while the robot drives.

## From wheel speeds to robot speed

There are four wheels but only three unknown speeds. The least squares solution (the pseudoinverse) is the forward kinematics:

```math
\begin{aligned}
v_x &= \frac{r}{4}\,(\omega_{fl} + \omega_{fr} + \omega_{rl} + \omega_{rr}) \\
v_y &= \frac{r}{4}\,(-\omega_{fl} + \omega_{fr} + \omega_{rl} - \omega_{rr}) \\
\omega_z &= \frac{r}{4k}\,(-\omega_{fl} + \omega_{fr} - \omega_{rl} + \omega_{rr})
\end{aligned}
```

The same as a matrix:

```math
\begin{bmatrix} v_x \\ v_y \\ \omega_z \end{bmatrix}
= \frac{r}{4}
\begin{bmatrix} 1 & 1 & 1 & 1 \\ -1 & 1 & 1 & -1 \\ -\frac{1}{k} & \frac{1}{k} & -\frac{1}{k} & \frac{1}{k} \end{bmatrix}
\begin{bmatrix} \omega_{fl} \\ \omega_{fr} \\ \omega_{rl} \\ \omega_{rr} \end{bmatrix}
```

The fourth wheel is useful for something else. Without slip, this is always true:

```math
\omega_{fl} + \omega_{fr} = \omega_{rl} + \omega_{rr}
```

If the measured wheel speeds don't fit this, a wheel is slipping.

## Odometry

With $\theta$ as the direction the robot looks, its position on the floor changes with

```math
\begin{aligned}
\dot{x} &= v_x \cos\theta - v_y \sin\theta \\
\dot{y} &= v_x \sin\theta + v_y \cos\theta \\
\dot{\theta} &= \omega_z
\end{aligned}
```

Adding this up over time gives `/odom`. Small errors add up too, which is why Nav2 corrects the position with the lidar.

## The speed limit

The signs in the matrix cover every combination, so there is always one wheel that has to do all three movements at the same time. It is the fastest one:

```math
\max_i |\omega_i| = \frac{|v_x| + |v_y| + k\,|\omega_z|}{r} \le \omega_{max}
\quad\Rightarrow\quad
|v_x| + |v_y| + k\,|\omega_z| \le 0.04 \cdot 52.5 = 2.1\ \text{m/s}
```

The robot can do 2.1 m/s forward, but not while it also slides or turns. When a command asks for too much, the program [`drive`](../src/wakebot_description/scripts/drive) makes all three speeds smaller by the same factor. The robot is slower then, but it still goes in the direction you asked for.

## In Python

```python
import numpy as np

r, k = 0.04, 0.23
J = np.array([[1, -1, -k], [1, 1, k], [1, 1, -k], [1, -1, k]]) / r

wheels = J @ [0.5, 0.3, 1.0]          # [-0.75, 25.75, 14.25, 10.75]
robot = np.linalg.pinv(J) @ wheels    # [0.5, 0.3, 1.0]
```

More about other kinds of wheels: [Wheeled mobile robot kinematics](https://control.ros.org/jazzy/doc/ros2_controllers/doc/mobile_robot_kinematics.html) in the ros2_control documentation.
