"""Use the lidar. Drive down the road, around the boxes, and touch nothing.

Terminal 1:   ros2 launch wakebot_warehouse easy.launch.py
Terminal 2:   ros2 run wakebot_warehouse add_box L 3 0
              ros2 run wakebot_warehouse add_box L 5 0.2
              ros2 run my_robot avoid_boxes

The lidar measures the distance all around, 10 times per second, on the topic "scan".
Three parts are missing: look for YOUR CODE. Hints: docs/ideas.md
"""

import math

import rclpy
from geometry_msgs.msg import TwistStamped
from my_robot.position import Position
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

FINISH = 8.0  # m down the road
SPEED = 0.4  # m/s
HALF = 0.28  # m: half of the robot (0.19), and 9 cm of room


class AvoidBoxes(Node):
    def __init__(self):
        super().__init__("avoid_boxes", parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.publisher = self.create_publisher(TwistStamped, "cmd_vel", 10)
        self.position = Position()
        self.side = 0  # to which side the robot goes around a box: 1 left, -1 right, 0 no box
        self.create_subscription(Odometry, "odom", self.position.update, 10)
        # sensors send a lot, and only the newest message counts: that is what qos_profile_sensor_data says
        self.create_subscription(LaserScan, "scan", self.on_scan, qos_profile_sensor_data)

    def on_scan(self, scan):
        points = []  # everything the lidar sees: (metres ahead, metres to the left)
        for i, distance in enumerate(scan.ranges):
            if not scan.range_min < distance < scan.range_max:
                continue
            angle = scan.angle_min + i * scan.angle_increment  # 0 is ahead, and plus is left
            # YOUR CODE 1: from angle and distance to a point. You need math.cos and math.sin
            points.append((99.0, 99.0))

        # YOUR CODE 2: how far can the robot drive straight on? Look only at points that are
        # ahead (more than 0) and in the way (less than HALF to the left or to the right). Take the nearest one.
        free = 0.0

        if self.position.x > FINISH:
            self.get_logger().info("Finished. Look back: do the boxes still stand in their place?")
            self.drive(0.0, 0.0)
            rclpy.shutdown()
            return
        forward, sideways = self.decide(points, free)
        self.get_logger().info(f"Free way: {free:.2f} m, side: {self.side}", throttle_duration_sec=0.5)
        self.drive(forward, sideways)

    def decide(self, points, free):
        """Returns the speed forward and to the left."""
        # YOUR CODE 3: what to do when something is in the way, nearer than 1 metre.
        # Choose a side (self.side), slide there, and drive slowly forward until the way is free again.
        if free < 1.0:
            return 0.0, 0.0
        # The way is free. Back to the blue line, but only when nothing stands beside the robot.
        back = -self.position.y
        if abs(back) < 0.05:
            self.side = 0
        if self.room(points, 1 if back > 0 else -1) < HALF + 0.15:
            back = 0.0
        return SPEED, max(-0.25, min(0.25, back))

    def room(self, points, side):
        """How much room is beside the robot: side 1 is left, -1 is right."""
        return min((left * side for ahead, left in points if abs(ahead) < 0.5 and left * side > 0), default=9.0)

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
        rclpy.spin(AvoidBoxes())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
