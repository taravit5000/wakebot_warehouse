"""Starts a ROS 2 node and closes it without noise."""

import os
import signal
import sys

import rclpy
from rclpy._rclpy_pybind11 import RCLError
from rclpy.executors import ExternalShutdownException


def end_with_terminal():
    """Somebody closes the terminal window: then the program can clean up, as after Ctrl+C. Call it after rclpy.init()."""

    def stop(*_):
        signal.signal(signal.SIGHUP, signal.SIG_IGN)  # once is enough
        raise KeyboardInterrupt

    for s in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(s, stop)


def run(make_node):
    rclpy.init()
    node = None
    try:
        node = make_node()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except RCLError:
        if rclpy.ok():  # a real problem, not just the end of the program
            raise
    sys.stdout.flush()
    signal.alarm(2)  # say goodbye to the other programs, but never take longer than this
    if node is not None:
        node.destroy_node()
    rclpy.try_shutdown()
    os._exit(0)  # Gazebo's Python library can crash while Python closes, so leave directly
