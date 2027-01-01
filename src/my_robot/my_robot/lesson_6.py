"""Lesson 6: a state machine. Your robot wins mission 3, and nobody touches it.

Terminal 1:   ros2 launch wakebot_warehouse easy.launch.py game:=true keys:=code mission:=3
Terminal 2:   ros2 run my_robot lesson_6

The mission: RECEIVING, then PACKING, then SHIPPING. The referee tells the next place on the topic "game/state".
A robot with a job always knows what it is doing now: its state. Here there are four:

    WAIT --> ROAD (drive along the road) --> ENTER (drive in to the place) --> LEAVE (back to the road) --> ROAD ...

Three parts are missing: look for YOUR CODE. Hints: docs/lessons.md
"""

import json

import rclpy
from geometry_msgs.msg import TwistStamped
from my_robot.position import Position
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from std_msgs.msg import String

PLACES = {"Z01": (2.35, 2.2), "Z04": (11.1, 2.0), "Z05": (14.0, 2.0)}  # metres along the road, metres to the left
FASTEST = 1.0  # m/s


class Lesson6(Node):
    def __init__(self):
        super().__init__("lesson_6", parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.publisher = self.create_publisher(TwistStamped, "cmd_vel", 10)
        self.position = Position()
        self.state, self.goal, self.finished = "WAIT", None, False
        self.create_subscription(Odometry, "odom", self.position.update, 10)
        self.create_subscription(String, "game/state", self.on_game, 10)
        self.create_timer(0.05, self.tick)

    def on_game(self, message):
        """The referee sends text in the form JSON, for example {"mission": 3, "goal": "Z04", "state": "running"}"""
        # YOUR CODE 1: json.loads(message.data) makes a dictionary from the text.
        # Put its "goal" into self.goal. When its "state" is "done", set self.finished to True.
        pass

    def tick(self):
        """20 times per second: first look if the state changes, then drive."""
        before = self.state
        self.state = self.next_state()
        if self.state != before:
            self.get_logger().info(f"{before} -> {self.state}, goal: {self.goal}")
        if self.finished:
            self.drive_to(self.position.x, self.position.y)
            self.get_logger().info("Mission finished!")
            rclpy.shutdown()
        elif self.state != "WAIT":
            self.drive_to(*self.target())

    def next_state(self):
        """Looks at the robot and the goal, and returns the state for now."""
        if self.goal not in PLACES:
            return "WAIT"
        along, inside = PLACES[self.goal]
        x, y = self.position.x, self.position.y
        # YOUR CODE 2: when does the state change?
        #   WAIT:  there is a goal now, so go to ROAD
        #   ROAD:  the robot is next to the place (abs(along - x) is less than 0.05), so go to ENTER
        #   ENTER: the referee has sent a new goal, so this place is no longer next to the robot: go to LEAVE
        #   LEAVE: the robot is on the road again (abs(y) is less than 0.05), so go to ROAD
        return self.state

    def target(self):
        """Where to drive in this state: (metres along the road, metres to the left)."""
        along, inside = PLACES[self.goal]
        # YOUR CODE 3: ROAD: to (along, 0). ENTER: to (along, inside). LEAVE: straight back to the road, so x stays
        return self.position.x, self.position.y

    def drive_to(self, x, y):
        """The P controller from lesson 2."""
        message = TwistStamped()
        message.header.stamp = self.get_clock().now().to_msg()
        message.twist.linear.x, message.twist.linear.y = (
            max(-FASTEST, min(FASTEST, 1.5 * missing)) for missing in (x - self.position.x, y - self.position.y)
        )
        message.twist.angular.z = -2.0 * self.position.turn  # stay straight
        self.publisher.publish(message)


def main(args=None):
    rclpy.init(args=args)
    try:
        rclpy.spin(Lesson6())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
