# Keeps this ROS 2 apart from every other ROS on your computer. setup.bash and setup.zsh load it.
# Your ~/.bashrc may load another ROS (for example Humble). Its folders would come before ours and break Python and Gazebo,
# so they go out of the lists of folders. This is only for this terminal: your other ROS stays as it is.
_ours_only() {
  printf '%s' "$1" | awk -v RS=: -v a="$PIXI_PROJECT_ROOT/" -v b="$CONDA_PREFIX/" '
    $0 != "" && !seen[$0]++ && (index($0 "/", a) == 1 || index($0 "/", b) == 1 || $0 !~ "^/opt/ros/|/(install|devel)(/|$)") {
      printf "%s%s", between, $0; between = ":" }'
}
for _name in PATH PYTHONPATH LD_LIBRARY_PATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH PKG_CONFIG_PATH \
  GZ_CONFIG_PATH GZ_SIM_RESOURCE_PATH GZ_SIM_SYSTEM_PLUGIN_PATH GZ_SIM_PHYSICS_ENGINE_PATH GZ_GUI_PLUGIN_PATH \
  GZ_GUI_RESOURCE_PATH GZ_RENDERING_PLUGIN_PATH GZ_RENDERING_RESOURCE_PATH OGRE_RESOURCE_PATH OGRE2_RESOURCE_PATH; do
  eval "_old=\"\${$_name:-}\""
  _new="$(_ours_only "$_old")"
  if [ -n "$_new" ]; then export "$_name=$_new"; else unset "$_name"; fi
done
unset _name _old _new
unset -f _ours_only
export COLCON_PREFIX_PATH="$PIXI_PROJECT_ROOT/tools/ros"                     # see tools/ros/local_setup.sh
export COLCON_EXTENSION_BLOCKLIST="colcon_core.prefix_path.ament"            # that file does this job here
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
# settings for real robots in a network: with them, the programs here would not find each other
unset ROS_LOCALHOST_ONLY ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT
