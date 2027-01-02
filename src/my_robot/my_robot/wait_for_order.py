"""Uses a service, a parameter and a launch file. A robot that waits for your order.

Terminal 1:   ros2 launch wakebot_warehouse easy.launch.py
Terminal 2:   ros2 launch my_robot my_robot.launch.py
Terminal 3:   ros2 service call /go std_srvs/srv/Trigger

A topic is like a radio: everybody can listen. A service is like a phone call: one question, one answer.
Three parts are missing here, and one in launch/my_robot.launch.py. Hints: docs/ideas.md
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
from std_srvs.srv import Trigger

ROUTE = [(2.35, 0.0), (2.35, 2.15), (2.35, 0.0), (0.0, 0.0)]  # to RECEIVING, and back to the charger


class WaitForOrder(Node):
    def __init__(self):
        super().__init__("wait_for_order", parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.publisher = self.create_publisher(TwistStamped, "cmd_vel", 10)
        self.create_subscription(Odometry, "odom", self.on_odom, 10)
        self.position, self.todo = Position(), []  # todo: the places that are still to visit

        # YOUR CODE 1: declare a parameter with the name "speed" and the value 0.5

        # YOUR CODE 2: make a service. Type: Trigger, name: "go", it calls self.on_go
        self.service = None
        if self.service is None or not self.has_parameter("speed"):
            sys.exit("The robot waits for your code: open src/my_robot/my_robot/wait_for_order.py")
        self.get_logger().info("Ready. Call me: ros2 service call /go std_srvs/srv/Trigger")

    def on_go(self, request, response):
        """Somebody called. Start the tour, and give an answer."""
        # YOUR CODE 3: is the robot still on its way (self.todo is not empty)? Then say no:
        #     response.success = False, and a text in response.message
        # Else put list(ROUTE) into self.todo and say yes.
        response.success = False
        response.message = "I don't know yet what to do"
        return response

    def on_odom(self, message):
        self.position.update(message)
        if not self.todo:
            return
        fastest = self.get_parameter("speed").value  # every time again: so you can change it while the robot drives
        ahead, left = self.todo[0][0] - self.position.x, self.todo[0][1] - self.position.y
        self.drive(*(max(-fastest, min(fastest, 1.5 * v)) for v in (ahead, left)))
        if math.hypot(ahead, left) < 0.03:
            self.todo.pop(0)
            self.get_logger().info(f"Places to go: {len(self.todo)}")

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
        rclpy.spin(WaitForOrder())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
