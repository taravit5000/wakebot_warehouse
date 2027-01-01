"""Opens a warehouse with the robot. easy.launch.py, medium.launch.py and hard.launch.py are short names for this.

The robot waits for your commands on /cmd_vel. Nothing else drives it: no keys, no game, unless you ask for it.

ros2 launch wakebot_warehouse easy.launch.py nav:=true
ros2 launch wakebot_warehouse easy.launch.py game:=true                               missions, a clock, and keys that drive
ros2 launch wakebot_warehouse warehouse.launch.py map:=/home/you/my_warehouse         your own map
ros2 launch wakebot_warehouse easy.launch.py spawn_robot:=false robot:=my_robot       your own robot
"""

import json
import os
import signal
import subprocess
import sys

from ament_index_python.packages import get_package_prefix
from ament_index_python.packages import get_package_share_directory as share
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    LogInfo,
    OpaqueFunction,
    Shutdown,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ARGS = {
    "map": ("easy", "easy, medium, hard, a yaml file in the folder maps, or the folder of a map"),
    "graphics": ("auto", "low, balanced or high. auto: low without a real graphics card, else balanced"),
    "nav": ("false", "true: Nav2 drives the robot to the place that you click in RViz"),
    "slam": ("false", "true: make the map yourself while you drive. Without missions"),
    "rviz": ("auto", "true or false. auto: RViz opens together with nav and slam"),
    "game": ("false", "true: missions, a clock, notes in the window, and keys that drive the robot"),
    "mission": ("1", "with the game: number of the first mission"),
    "sound": ("true", "false: no sound"),
    "volume": ("0.6", "0 to 1"),
    "record": ("", "also save the sound in this WAV file"),
    "gui": ("true", "false: no Gazebo window"),
    "keys": ("true", "with the game: code: only your program drives. false: no keys at all"),
    "speed": ("0.25", "with the game: m/s, how fast the keys drive. In the window, + and - change it"),
    "autopilot": ("false", "true: the game, and the robot plays it by itself"),
    "spawn_robot": ("true", "false: you bring your own robot"),
    "robot": ("wakebot", "name of the robot model in Gazebo"),
}
# what the robot sensors deliver in each graphics preset: camera width, pictures per second, lidar points
SENSORS = {"low": ("320", "10", "360"), "balanced": ("640", "15", "720"), "high": ("640", "30", "720")}


def find_map(name):
    """The name of a yaml file in the folder maps, or a folder that build_map made."""
    ours = os.path.join(share("wakebot_warehouse"), "maps", name)
    folder = ours if os.path.isfile(os.path.join(ours, "scene.json")) else name
    if not os.path.isfile(os.path.join(folder, "scene.json")):
        raise RuntimeError(
            f"I cannot find the map {name}. Did you build the workspace after you added it? (colcon build)"
        )
    return os.path.abspath(folder)


def best_graphics():
    """What fits this computer: low when the graphics chip is only a small one inside the processor."""
    program = f"{get_package_prefix('wakebot_description')}/lib/wakebot_description/graphics_card"
    try:
        ask = [sys.executable, program, "--settings"]
        small = json.loads(subprocess.run(ask, capture_output=True, text=True, timeout=30).stdout)[2]
    except (OSError, ValueError, subprocess.TimeoutExpired):
        small = True
    return "low" if small else "balanced"


def setup(context):
    a = {k: LaunchConfiguration(k).perform(context) for k in ARGS}
    auto = a["graphics"] == "auto"
    if auto:
        a["graphics"] = best_graphics()
    if a["graphics"] not in SENSORS:
        raise RuntimeError("graphics must be auto, low, balanced or high")
    here = find_map(a["map"])
    scene = os.path.join(here, "scene.json")
    world = os.path.join(here, f"world_{a['graphics']}.sdf")
    on = {k: v == "true" for k, v in a.items()}
    on["game"] |= on["autopilot"]
    window = os.path.join(here, f"{'game' if on['game'] else 'window'}_{a['graphics']}.config")
    on["rviz"] |= a["rviz"] == "auto" and (on["nav"] or on["slam"])
    if on["game"] and on["slam"]:
        raise RuntimeError("slam and game do not work together: a mission moves the robot, and the new map breaks")
    sim = {"use_sim_time": True}
    about = sim | {"scene": scene, "robot": a["robot"]}
    include = lambda package, file, **args: IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(share(package), "launch", file)),
        launch_arguments=args.items(),
    )
    again = dict(respawn=True, respawn_delay=1.0)  # a program that stops by mistake comes back after a second
    nodes = [LogInfo(msg=f"Graphics: {a['graphics']}" + ". Change it with graphics:=low, balanced or high" * auto)]
    if on["spawn_robot"]:
        width, rate, points = SENSORS[a["graphics"]]
        nodes += [
            include(
                "wakebot_description",
                "sim.launch.py",
                gui=a["gui"],
                world=world,
                window=window,
                clock="false",
                screen="true",
                camera_width=width,
                camera_rate=rate,
                camera_smooth="1" if a["graphics"] == "low" else "4",
                lidar_points=points,
                reflections=str(a["graphics"] != "low").lower(),
            ),
            Node(
                package="wakebot_screen",
                executable="robot_screen",
                parameters=[sim | {"show": "auto", "name": "WAKEBOT"}],
                **again,
            ),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                name="screen_bridge",
                arguments=["/screen/dots@sensor_msgs/msg/Image]gz.msgs.Image"],
            ),
        ]
    else:
        nodes.append(
            include("wakebot_description", "gazebo.launch.py", world=world, window=window, gui=a["gui"])
        )
    nodes.append(Node(package="wakebot_warehouse", executable="clock", parameters=[{"scene": scene}], **again))
    if on["game"]:
        nodes += [
            Node(
                package="wakebot_warehouse",
                executable="missions",
                output="screen",
                parameters=[about | {"mission": int(a["mission"])}],
                **again,
            ),
            Node(package="wakebot_warehouse", executable="label_reader", parameters=[sim], **again),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                name="board_bridge",
                arguments=["/game/board@sensor_msgs/msg/Image]gz.msgs.Image"],
            ),
        ]
    with open(scene) as f:
        if json.load(f)["carts"]:
            nodes.append(Node(package="wakebot_warehouse", executable="traffic", parameters=[about], **again))
    if on["sound"] or a["record"]:
        nodes.append(
            Node(
                package="wakebot_sound",
                executable="robot_sound",
                parameters=[
                    {
                        "scene": scene,
                        "robot": a["robot"],
                        "volume": float(a["volume"]),
                        "record": a["record"],
                        "player": "auto" if on["sound"] else "none",
                    }
                ],
            )
        )
    if on["game"] and on["gui"] and a["keys"] != "false":
        closed = lambda event, _: Shutdown(reason="X") if event.returncode in (0, -signal.SIGALRM) else None
        nodes.append(
            Node(
                package="wakebot_warehouse",
                executable="keys",
                output="screen",
                parameters=[{"speed": float(a["speed"]), "drive": a["keys"] != "code"}],
                on_exit=closed,
            )
        )
    if on["autopilot"]:
        nodes.append(
            Node(
                package="wakebot_warehouse",
                executable="autopilot",
                output="screen",
                parameters=[sim | {"scene": scene}],
            )
        )
    params = os.path.join(share("wakebot_warehouse"), "config", "nav2.yaml")
    if on["nav"]:
        nav = dict(use_sim_time="true", params_file=params, autostart="true", use_composition="False")
        nodes.append(
            TimerAction(
                period=8.0,
                actions=[
                    include(
                        "nav2_bringup", "localization_launch.py", map=os.path.join(here, "map.yaml"), **nav
                    ),
                    include("nav2_bringup", "navigation_launch.py", **nav),
                ],
            )
        )
    if on["slam"]:
        nodes.append(
            TimerAction(
                period=8.0,
                actions=[
                    include(
                        "slam_toolbox",
                        "online_async_launch.py",
                        use_sim_time="true",
                        slam_params_file=os.path.join(share("wakebot_warehouse"), "config", "slam.yaml"),
                    )
                ],
            )
        )
    if on["rviz"]:
        nodes.append(
            Node(
                package="rviz2",
                executable="rviz2",
                arguments=["-d", os.path.join(share("wakebot_warehouse"), "rviz", "navigate.rviz")],
                parameters=[sim],
            )
        )
    return nodes


def generate_launch_description():
    return LaunchDescription(
        [DeclareLaunchArgument(k, default_value=v, description=d) for k, (v, d) in ARGS.items()]
        + [OpaqueFunction(function=setup)]
    )
