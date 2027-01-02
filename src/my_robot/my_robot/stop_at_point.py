"""Stop exactly at the right place. Uses a subscriber.

Terminal 1:   ros2 launch wakebot_warehouse easy.launch.py
Terminal 2:   ros2 run my_robot stop_at_point

In drive_to_place the robot counted seconds. Now it listens to its wheels: the topic "odom" tells where it is.
Three parts are missing: look for YOUR CODE. Hints: docs/ideas.md
"""

import math
import sys

import rclpy
from geometry_msgs.msg import TwistStamped
from my_robot.position import Position
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter

TARGETS = [(2.35, 0.0), (2.35, 2.15)]  # metres ahead, metres to the left, seen from the start
KP = 1.5  # how hard the robot corrects: m/s for every metre that is missing
FASTEST = 0.6  # m/s


def limit(speed):
    return max(-FASTEST, min(FASTEST, speed))


class StopAtPoint(Node):
    def __init__(self):
        super().__init__("stop_at_point", parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.publisher = self.create_publisher(TwistStamped, "cmd_vel", 10)
        self.position, self.number = Position(), 0
        # YOUR CODE 1: make a subscription. Type: Odometry, topic: "odom", it calls self.on_odom, queue: 10
        self.subscription = None
        if self.subscription is None:
            sys.exit("The robot waits for your code: open src/my_robot/my_robot/stop_at_point.py")

    def on_odom(self, message):
        """ROS 2 calls this every time when the wheels send a new position."""
        self.position.update(message)
        x, y = self.position.x, self.position.y  # where the robot is
        target_x, target_y = TARGETS[self.number]  # where it should be

        # YOUR CODE 2: how many metres are missing, ahead and to the left?
        ahead, left = 9.9, 9.9

        # YOUR CODE 3: the speed. Far away: fast. Near: slow. That is a P controller: KP times what is missing.
        # Use limit(), or the robot gets too fast.
        forward, sideways = 0.0, 0.0

        self.get_logger().info(f"Missing: {ahead:.2f} m, {left:.2f} m", throttle_duration_sec=0.5)
        self.drive(forward, sideways)
        if math.hypot(ahead, left) < 0.02:
            self.number += 1
            self.get_logger().info(f"Target {self.number} reached")
            if self.number == len(TARGETS):
                self.drive(0.0, 0.0)
                rclpy.shutdown()

    def drive(self, forward, left):
        message = TwistStamped()
        message.header.stamp = self.get_clock().now().to_msg()
        message.twist.linear.x = forward
        message.twist.linear.y = left
        message.twist.angular.z = -2.0 * self.position.turn  # stay straight
        self.publisher.publish(message)


def main(args=None):
    rclpy.init(args=args)
    try:
        rclpy.spin(StopAtPoint())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
