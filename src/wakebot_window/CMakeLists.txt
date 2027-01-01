cmake_minimum_required(VERSION 3.17)
project(wakebot_window)
cmake_policy(SET CMP0100 NEW)  # Qt looks into .hh files too
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_AUTOMOC ON)
find_package(ament_cmake REQUIRED)
find_package(gz_gui_vendor REQUIRED)
find_package(gz_rendering_vendor REQUIRED)
find_package(gz-gui8 REQUIRED)
find_package(gz-rendering8 REQUIRED)

qt5_add_resources(resources src/WarehousePanel.qrc)
add_library(WarehousePanel SHARED src/WarehousePanel.cc src/WarehousePanel.hh ${resources})
target_link_libraries(WarehousePanel gz-gui8::gz-gui8 gz-rendering8::gz-rendering8)
target_link_options(WarehousePanel PRIVATE "LINKER:--as-needed,--no-undefined")
install(TARGETS WarehousePanel LIBRARY DESTINATION lib)

ament_environment_hooks("${CMAKE_CURRENT_SOURCE_DIR}/env-hooks/window.dsv.in")
ament_package()
