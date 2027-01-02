"""Starts your programs together. It belongs to wait_for_order:   ros2 launch my_robot my_robot.launch.py"""

from launch import LaunchDescription
from launch_ros.actions import Node  # noqa: F401  you need it for your line


def generate_launch_description():
    programs = []
    # YOUR CODE 4: start wait_for_order from the package my_robot, with the parameter speed 0.8:
    # programs.append(Node(package=..., executable=..., output="screen", parameters=[{"speed": ...}]))
    return LaunchDescription(programs)
