"""ros2 launch wakebot_warehouse medium.launch.py     all options: ros2 launch wakebot_warehouse medium.launch.py --show-args"""

from wakebot_warehouse.start import start


def generate_launch_description():
    return start("medium")
