"""For launch/easy.launch.py, medium.launch.py and hard.launch.py."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def start(name):
    """Opens one warehouse. All options of warehouse.launch.py work here too: graphics:=low, nav:=true ..."""
    here = os.path.join(get_package_share_directory("wakebot_warehouse"), "launch", "warehouse.launch.py")
    return LaunchDescription(
        [IncludeLaunchDescription(PythonLaunchDescriptionSource(here), launch_arguments=[("map", name)])]
    )
