"""Opens Gazebo: the simulation and its window, as two programs. Started as one, they sometimes wait for each other.

gz_sim.launch.py from ros_gz_sim does nearly the same, but there Gazebo can stay open in the background, because a shell
stands between ROS and Gazebo. Here Gazebo itself gets the message to stop.
"""

import json
import os
import shutil
import signal
import subprocess
import sys

from ament_index_python.packages import get_package_prefix
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    LogInfo,
    OpaqueFunction,
    SetLaunchConfiguration,
    Shutdown,
)
from launch.substitutions import LaunchConfiguration


def ask(program, *args):
    """What one of our small programs answers."""
    file = f"{get_package_prefix('wakebot_description')}/lib/wakebot_description/{program}"
    try:
        done = subprocess.run([sys.executable, file, *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip()


def setup(context):
    world, window, gui = (LaunchConfiguration(k).perform(context) for k in ("world", "window", "gui"))
    gz = shutil.which("gz")
    if gz is None:
        raise RuntimeError("Gazebo is not installed: I cannot find the program gz")
    # gz is a Ruby program. Without this line Gazebo does not notice that somebody closed the terminal window.
    ruby = ["ruby", "-e", "trap('HUP', 'SYSTEM_DEFAULT'); load ARGV.shift"]
    add_ons = [os.environ.get(k, "") for k in ("GZ_SIM_SYSTEM_PLUGIN_PATH", "LD_LIBRARY_PATH")]
    # Gazebo adds these three at the start, in one thread, while another thread reads the settings. Sometimes the window crashed
    # then. When they are already there, even empty, Gazebo only changes them, and nothing breaks.
    settings = {k: os.environ.get(k, "") for k in ("SDF_PATH", "GZ_FILE_PATH", "GZ_SIM_RESOURCE_PATH")}
    settings["GZ_SIM_SYSTEM_PLUGIN_PATH"] = os.pathsep.join(filter(None, add_ons))
    notes = list(filter(None, [ask("close_old")]))
    # laptops with two graphics cards: take the one from NVIDIA
    card, choice, _ = json.loads(ask("graphics_card", "--settings") or '["", {}, true]')
    settings |= choice
    if "llvmpipe" in card:
        card = "none. The processor draws the pictures, and that is slow"
    notes.append(f"Graphics card: {card or 'not found'}")
    # Whatever happens to ros2 launch, Gazebo stops together with it. Otherwise it stays in the background
    together = ["setpriv", "--pdeathsig", "KILL"] if shutil.which("setpriv") else []

    def program(name, *args, on_exit=Shutdown()):
        return ExecuteProcess(
            cmd=[*together, *ruby, gz, "sim", *args, "--force-version", "8"],
            name=name,
            output="screen",
            additional_env=settings,
            on_exit=on_exit,
        )

    def open_window(tries=3):
        def closed(event, context):
            """You closed the window: then everything closes. It crashed: then it opens again."""
            crashed = event.returncode in (-signal.SIGSEGV, -signal.SIGABRT, -signal.SIGBUS)
            if crashed and tries and not context.is_shutdown:
                return [LogInfo(msg="The Gazebo window crashed. It opens again."), open_window(tries - 1)]
            return Shutdown()

        design = ["--gui-config", window] if window else []
        return program("gazebo_window", "-g", *design, on_exit=closed)

    return [*(LogInfo(msg=n) for n in notes), program("gazebo", "-r", "-s", world)] + ([open_window()] if gui == "true" else [])


def generate_launch_description():
    return LaunchDescription(
        [
            # a program that does not answer at the end gets 3 and then 2 more seconds, not 5 and 5 as usual
            SetLaunchConfiguration("sigterm_timeout", "3"),
            SetLaunchConfiguration("sigkill_timeout", "2"),
            DeclareLaunchArgument("world", description="SDF file"),
            DeclareLaunchArgument(
                "window", default_value="", description="settings file for your own window"
            ),
            DeclareLaunchArgument("gui", default_value="true", description="false: no window"),
            OpaqueFunction(function=setup),
        ]
    )
