"""Drive to RECEIVING with code. Uses a publisher.

Terminal 1:   ros2 launch wakebot_warehouse easy.launch.py
Terminal 2:   ros2 run my_robot drive_to_place

RECEIVING is 2.35 m ahead, and then 2.15 m to the left. Three parts are missing: look for YOUR CODE.
What they mean, and hints: docs/ideas.md
"""

import sys

import rclpy
from geometry_msgs.msg import TwistStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter

# YOUR CODE 3: the way to RECEIVING. Every line is: seconds, speed forward (m/s), speed to the left (m/s)
STEPS = [
    (2.0, 0.3, 0.0),  # this goes only 2.0 s * 0.3 m/s = 0.6 m forward
]


class DriveToPlace(Node):
    def __init__(self):
        # use_sim_time: this program uses the clock of the warehouse, also when the simulation runs slowly
        super().__init__("drive_to_place", parameter_overrides=[Parameter("use_sim_time", value=True)])
        # YOUR CODE 1: make a publisher. Message type: TwistStamped, topic: "cmd_vel", queue: 10
        self.publisher = None
        if self.publisher is None:
            sys.exit("The robot waits for your code: open src/my_robot/my_robot/drive_to_place.py")
        self.start = None
        self.create_timer(0.05, self.tick)  # calls tick() 20 times per second

    def tick(self):
        now = self.get_clock().now().nanoseconds / 1e9
        if self.start is None:
            self.start = now
        seconds = now - self.start
        for duration, forward, left in STEPS:
            if seconds < duration:
                self.drive(forward, left)
                return
            seconds -= duration
        self.drive(0.0, 0.0)
        self.get_logger().info("All steps are finished")
        rclpy.shutdown()

    def drive(self, forward, left):
        message = TwistStamped()
        message.header.stamp = self.get_clock().now().to_msg()
        # YOUR CODE 2: put forward into message.twist.linear.x, and left into message.twist.linear.y.
        # Then send the message with your publisher.
        pass


def main(args=None):
    rclpy.init(args=args)
    try:
        rclpy.spin(DriveToPlace())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
