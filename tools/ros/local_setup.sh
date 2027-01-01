# Every workspace that you build after "source setup.bash" loads this file first, because tools/env.sh puts this folder into
# COLCON_PREFIX_PATH. It loads ROS 2 Jazzy. So in a new terminal you only need the usual line: source install/setup.bash
_root="$(cd "$COLCON_CURRENT_PREFIX/../.." && pwd)"
if [ "$CONDA_PREFIX" != "$_root/.pixi/envs/default" ]; then
  WAKEBOT_ONLY_ROS=1
  if [ -n "$ZSH_VERSION" ]; then . "$_root/setup.zsh"; else . "$_root/setup.bash"; fi
  unset WAKEBOT_ONLY_ROS
fi
unset _root
