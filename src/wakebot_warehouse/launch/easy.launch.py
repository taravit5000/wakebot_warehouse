"""ros2 launch wakebot_warehouse easy.launch.py     all options: ros2 launch wakebot_warehouse easy.launch.py --show-args"""

from wakebot_warehouse.start import start


def generate_launch_description():
    return start("easy")
