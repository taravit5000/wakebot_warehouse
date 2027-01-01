"""The robot in Gazebo, on an empty floor. Drive it with /cmd_vel, for example: ros2 run teleop_twist_keyboard teleop_twist_keyboard"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    RegisterEventHandler,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare("wakebot_description")
    robot = Command(
        [
            "xacro ",
            PathJoinSubstitution([share, "urdf", "wakebot.urdf.xacro"]),
            " sim:=true screen:=",
            LaunchConfiguration("screen"),
            " camera_width:=",
            LaunchConfiguration("camera_width"),
            " camera_rate:=",
            LaunchConfiguration("camera_rate"),
            " camera_smooth:=",
            LaunchConfiguration("camera_smooth"),
            " lidar_points:=",
            LaunchConfiguration("lidar_points"),
            " reflections:=",
            LaunchConfiguration("reflections"),
        ]
    )
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([share, "launch", "gazebo.launch.py"])),
        launch_arguments={k: LaunchConfiguration(k) for k in ("world", "window", "gui")}.items(),
    )
    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=["-topic", "robot_description", "-name", "wakebot", "-z", "0.02"],
    )
    controllers = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "mecanum_controller",
            "pan_tilt_controller",
            # a slow computer needs more than the usual 5 s
            "--controller-manager-timeout",
            "120",
            "--switch-timeout",
            "120",
            "--service-call-timeout",
            "120",
            # the usual names for the odometry, as Nav2 expects them
            "--controller-ros-args",
            "-r /mecanum_controller/odometry:=/odom",
            "--controller-ros-args",
            "-r /mecanum_controller/tf_odometry:=/tf",
        ],
    )
    return LaunchDescription(
        [
            DeclareLaunchArgument("gui", default_value="true"),
            DeclareLaunchArgument("camera_width", default_value="640"),
            DeclareLaunchArgument("camera_rate", default_value="15"),
            DeclareLaunchArgument(
                "camera_smooth", default_value="4", description="1 is faster, 4 has smooth edges"
            ),
            DeclareLaunchArgument("lidar_points", default_value="720"),
            DeclareLaunchArgument("reflections", default_value="true", description="false is faster"),
            DeclareLaunchArgument(
                "screen", default_value="false", description="true needs the wakebot_screen package"
            ),
            DeclareLaunchArgument(
                "clock", default_value="true", description="false: you bring /clock yourself"
            ),
            DeclareLaunchArgument(
                "window", default_value="", description="settings file for your own window"
            ),
            DeclareLaunchArgument("world", default_value=PathJoinSubstitution([share, "worlds", "flat.sdf"])),
            gazebo,
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                parameters=[
                    {"robot_description": ParameterValue(robot, value_type=str), "use_sim_time": True}
                ],
            ),
            Node(
                package="wakebot_description",
                executable="drive",
                parameters=[{"use_sim_time": True}],
                respawn=True,
                respawn_delay=1.0,
            ),
            spawn,
            RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=[controllers])),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                arguments=[
                    "/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
                    "/imu@sensor_msgs/msg/Imu[gz.msgs.IMU",
                    "/camera/image@sensor_msgs/msg/Image[gz.msgs.Image",
                    "/camera/depth_image@sensor_msgs/msg/Image[gz.msgs.Image",
                    "/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo",
                    "/ptz_camera/image@sensor_msgs/msg/Image[gz.msgs.Image",
                ],
            ),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                name="clock_bridge",
                arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"],
                condition=IfCondition(LaunchConfiguration("clock")),
            ),
            # Points from the depth image. Gazebo's own /camera/points has x forward but names the optical frame, so it shows up rotated.
            Node(
                package="depth_image_proc",
                executable="point_cloud_xyzrgb_node",
                parameters=[{"use_sim_time": True}],
                remappings=[
                    ("rgb/camera_info", "/camera/camera_info"),
                    ("rgb/image_rect_color", "/camera/image"),
                    ("depth_registered/image_rect", "/camera/depth_image"),
                    ("points", "/camera/points"),
                ],
            ),
        ]
    )
