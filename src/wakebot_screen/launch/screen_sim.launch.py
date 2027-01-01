"""The robot in a room in Gazebo, with its dot screen live. It drives by itself unless drive:=false."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    here = FindPackageShare("wakebot_screen")
    return LaunchDescription(
        [
            DeclareLaunchArgument("gui", default_value="true"),
            DeclareLaunchArgument(
                "drive", default_value="true", description="true: the robot drives a small tour by itself"
            ),
            DeclareLaunchArgument(
                "rviz",
                default_value="false",
                description="true: also open RViz with the lidar and the screen",
            ),
            DeclareLaunchArgument(
                "show", default_value="auto", description="auto, demo or the name of one screen"
            ),
            DeclareLaunchArgument("name", default_value="WAKEBOT"),
            DeclareLaunchArgument("world", default_value=PathJoinSubstitution([here, "worlds", "room.sdf"])),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    PathJoinSubstitution([FindPackageShare("wakebot_description"), "launch", "sim.launch.py"])
                ),
                launch_arguments={
                    "gui": LaunchConfiguration("gui"),
                    "world": LaunchConfiguration("world"),
                    "screen": "true",
                }.items(),
            ),
            Node(
                package="wakebot_screen",
                executable="robot_screen",
                output="screen",
                parameters=[
                    {
                        "use_sim_time": True,
                        "show": LaunchConfiguration("show"),
                        "name": LaunchConfiguration("name"),
                    }
                ],
            ),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                name="screen_bridge",
                arguments=["/screen/dots@sensor_msgs/msg/Image]gz.msgs.Image"],
            ),
            Node(
                package="wakebot_screen",
                executable="demo_drive",
                condition=IfCondition(LaunchConfiguration("drive")),
                parameters=[{"use_sim_time": True}],
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                condition=IfCondition(LaunchConfiguration("rviz")),
                arguments=["-d", PathJoinSubstitution([here, "launch", "screen.rviz"])],
                parameters=[{"use_sim_time": True}],
            ),
        ]
    )
