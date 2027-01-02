"""Use the camera. Follow the blue line to the end of the road.

Terminal 1:   ros2 launch wakebot_warehouse easy.launch.py
Terminal 2:   ros2 run my_robot follow_line

A picture is a big table of numbers: for example 480 rows, 640 columns, 3 colours. OpenCV finds the blue ones.
Three parts are missing: look for YOUR CODE. Hints: docs/ideas.md
"""

import cv2
import numpy as np
import rclpy
from geometry_msgs.msg import TwistStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

SPEED = 0.4  # m/s
KP, KD = 1.6, 0.12


class FollowLine(Node):
    def __init__(self):
        super().__init__("follow_line", parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.publisher = self.create_publisher(TwistStamped, "cmd_vel", 10)
        self.create_subscription(Image, "camera/image", self.on_picture, qos_profile_sensor_data)
        self.line = self.width = None  # the column of the line in the last picture, and its width
        self.last_error = self.lost = 0
        self.time = None

    def is_blue(self, picture):
        """Returns a table with the same size as the picture: 255 where it is blue, 0 where it is not."""
        hsv = cv2.cvtColor(picture, cv2.COLOR_RGB2HSV)  # colour tone, strength, brightness
        # YOUR CODE 1: cv2.inRange(hsv, LOW, HIGH). The blue of the line: tone 100 to 118, strength 150 to 255,
        # brightness 40 to 255. LOW has the three small numbers, HIGH the three big ones.
        return np.zeros(hsv.shape[:2], np.uint8)

    def on_picture(self, message):
        picture = np.frombuffer(message.data, np.uint8).reshape(message.height, message.width, 3)
        strip = picture[int(message.height * 0.82) : int(message.height * 0.88)]  # the floor in front of the robot
        line = self.choose(self.is_blue(strip))
        if line is None:
            self.lost += 1
            self.get_logger().info("I don't see a blue line", throttle_duration_sec=1.0)
            self.drive(0.0, 0.0)
            if self.time is not None and self.lost > 10:
                self.get_logger().info("The line ends here. Finished")
                rclpy.shutdown()
            return
        self.line, self.lost = line, 0

        # YOUR CODE 2: the error. The line in the middle of the picture: 0. At the left edge: 1. At the right edge: -1.
        # line is the column, and message.width is how many columns the picture has.
        error = 0.0

        now = message.header.stamp.sec + message.header.stamp.nanosec * 1e-9
        dt = max(0.01, now - self.time) if self.time is not None else 1.0
        # YOUR CODE 3: the PD controller. P: KP times the error. D: KD times how fast the error changes,
        # and that is (error - self.last_error) / dt
        turn = 0.0
        self.last_error, self.time = error, now
        self.drive(SPEED * (1.0 - 0.6 * min(1.0, abs(error))), turn)

    def choose(self, blue):
        """The column of the line. At a fork there are two lines: stay on the one from the last picture."""
        columns = np.nonzero(blue.mean(axis=0) > 127)[0]  # columns that are mostly blue
        if columns.size == 0:
            return None
        parts = np.split(columns, np.nonzero(np.diff(columns) > 3)[0] + 1)  # one part for every line
        last = blue.shape[1] / 2 if self.line is None else self.line
        part = min(parts, key=lambda p: np.abs(p - last).min())
        self.width = min(self.width or blue.shape[1], part.size)
        half = self.width / 2
        return float(np.clip(last, part[0] + half, max(part[0] + half, part[-1] + 1 - half)))

    def drive(self, forward, turn):
        message = TwistStamped()
        message.header.stamp = self.get_clock().now().to_msg()
        message.twist.linear.x = forward
        message.twist.angular.z = turn
        self.publisher.publish(message)


def main(args=None):
    rclpy.init(args=args)
    try:
        rclpy.spin(FollowLine())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
