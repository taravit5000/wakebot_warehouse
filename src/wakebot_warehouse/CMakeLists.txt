cmake_minimum_required(VERSION 3.12)
project(wakebot_warehouse)
find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package(wakebot_warehouse)
install(DIRECTORY wakebot_warehouse/fonts DESTINATION ${PYTHON_INSTALL_DIR}/wakebot_warehouse)
install(PROGRAMS
  scripts/add_box scripts/autopilot scripts/benchmark scripts/build_map scripts/clock scripts/experiments scripts/keys
  scripts/label_reader scripts/missions scripts/traffic scripts/verify
  DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY launch config rviz DESTINATION share/${PROJECT_NAME})

# Every maps/NAME.yaml becomes a warehouse: 3D shapes, labels, missions and the map for Nav2. This takes about a minute.
# Your own map works the same way: put a yaml file in maps, build, and start it with map:=NAME
file(GLOB settings CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/maps/*.yaml)
set(code layout looks pictures products room sdf shade shapes signs world)  # the files that make the maps
list(TRANSFORM code REPLACE "(.+)" "${CMAKE_CURRENT_SOURCE_DIR}/wakebot_warehouse/\\1.py")
foreach(file ${settings})
  get_filename_component(name ${file} NAME_WE)
  set(folder ${CMAKE_CURRENT_BINARY_DIR}/maps/${name})
  add_custom_command(
    OUTPUT ${folder}/scene.json
    COMMAND ${CMAKE_COMMAND} -E env "PYTHONPATH=${CMAKE_CURRENT_SOURCE_DIR}:$ENV{PYTHONPATH}"
      $<TARGET_FILE:Python3::Interpreter> ${CMAKE_CURRENT_SOURCE_DIR}/scripts/build_map ${file} ${folder}
    DEPENDS ${file} ${code} ${CMAKE_CURRENT_SOURCE_DIR}/scripts/build_map ${CMAKE_CURRENT_SOURCE_DIR}/config/boxes.yaml
    COMMENT "Building the warehouse ${name}")
  list(APPEND scenes ${folder}/scene.json)
endforeach()
add_custom_target(maps ALL DEPENDS ${scenes})
install(FILES ${settings} DESTINATION share/${PROJECT_NAME}/maps)
install(DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/maps DESTINATION share/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(warehouse test TIMEOUT 1800 ENV PYTEST_DISABLE_PLUGIN_AUTOLOAD=1)
endif()
ament_package()
