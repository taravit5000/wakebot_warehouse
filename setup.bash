# Loads ROS 2 Jazzy, Gazebo and this workspace into your terminal:   source setup.bash
#
# The first time it also downloads them (about 1.3 GB). They stay in this folder: nothing on your computer changes, and
# another ROS that you have, for example Humble, still works. Pixi (https://pixi.sh) does this work.
# Do you have Ubuntu 24.04 with ROS 2 Jazzy? Then you can use that, and you don't need this file (see the README).

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  echo "Please type:  source setup.bash"
  exit 1
fi
_here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_pixi="$(type -P pixi || echo "${PIXI_HOME:-$HOME/.pixi}/bin/pixi")"
if [ ! -x "$_pixi" ]; then
  echo "First install Pixi, the program that downloads ROS 2 into this folder. It needs no password:"
  if type -P curl > /dev/null; then
    echo "  curl -fsSL https://pixi.sh/install.sh | sh"
  else
    echo "  wget -qO- https://pixi.sh/install.sh | sh"
  fi
  echo "Then try again:  source setup.bash"
  unset _here _pixi
  return 1
fi
_first=""
if [ ! -d "$_here/.pixi/envs/default" ]; then
  _first=1
  echo "Getting ROS 2 Jazzy and Gazebo. Only the first time, about 1.3 GB ..."
fi
if _hook="$("$_pixi" shell-hook --shell bash --change-ps1 false --manifest-path "$_here/pixi.toml")"; then
  unset ROS_DISTRO
  eval "$_hook"
  # the Tab key completes ros2 and colcon commands
  . "$CONDA_PREFIX/share/ros2cli/environment/ros2-argcomplete.bash"
  . "$CONDA_PREFIX/share/colcon_argcomplete/hook/colcon-argcomplete.bash"
  if [ -z "$WAKEBOT_ONLY_ROS" ] && [ -f "$_here/install/setup.bash" ]; then
    . "$_here/install/setup.bash"
  fi
  if [ -n "$_first" ]; then
    echo "ROS 2 Jazzy is ready. If you see a warning about post-link scripts: it does not matter. Next:  colcon build"
  fi
  unset _here _pixi _hook _first
else
  echo "That did not work. Is there an internet connection, and 8 GB of free disk? Type it again: it continues where it stopped."
  unset _here _pixi _hook _first
  return 1
fi
