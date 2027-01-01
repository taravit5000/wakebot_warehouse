# What changed

## 0.2.0

**New**
- Only normal ROS 2 commands: `colcon build`, `source install/setup.bash`, `ros2 launch wakebot_warehouse easy.launch.py`. `source setup.bash` gets ROS 2 Jazzy for computers that don't have it
- The normal start is only the warehouse and the robot, in the normal Gazebo window, as you know it from other robots. Missions, clock, notes and driving keys come with `game:=true`
- The robot as CAD files in the folder `cad`: STEP, STL, GLB, single parts, cut files, a drawing with all sizes, and a parts list
- Six lessons in the package `my_robot`: you write the missing lines. There are no finished example programs any more
- `/cmd_vel` understands both message types, `TwistStamped` and `Twist`, so `teleop_twist_keyboard` and older programs work
- Your own map: one yaml file in the folder `maps`, then `colcon build`
- Boxes with standard sizes, a mass, a readable label and a number. One settings file, a product list, a sheet on the wall, and the label of every box that you click on
- Mission 7 in the easy warehouse: sort the boxes
- Printed notes in the window (mission, keys, box label), four views, and keys that work in the window
- The robot shows its status on its face
- Programs to measure it: `benchmark`, `verify` and `experiments`. `add_box` puts a box into the open warehouse

**Better**
- The robot that plays by itself uses only its sensors. Before, it knew where the boxes and the closed aisles are
- It drives around boxes that stand on the line, checks before every command that it can still brake, and leaves a place where it does not come forward
- A flat test world (`flat_world.py`) with the real programs of the robot, the carts and the referee: one tour takes 4 seconds
- Bumps are measured with contact sensors. Before, they were calculated from positions
- Lidar, cameras and motion sensor have noise
- Much faster: the 3D model of the robot has 7 times fewer triangles, light and shade are painted, the label reader needs a third of the time
- Softer, more realistic wheel sound, a quiet hall, and a key to switch it off
- Night shift: lit signs, emergency exit, lamps above the road

**Repaired**
- The moving camera saw the camera in front of it: a grey bar and circles in the picture. Now it stands 20 mm higher
- With `teleop_twist_keyboard` the robot stuttered at the start, because the keyboard waits half a second before it repeats a key
- Mission 7 of the easy warehouse stopped the program that counts the missions, and the notes froze. A program that stops by mistake now also starts again by itself
- The view jumped when you moved it with the mouse: 300 points turned it by 875 degrees. Now it is always 60 degrees, also on a slow computer
- The notes in the window jumped up and down when the simulation ran at about 90 % of real time
- The view behind the robot went up and down next to shelves. It also stays calm now when you turn in an aisle
- The Gazebo window could crash at the start
- *Start again* could hang for a second, and sometimes the clock started before the robot moved
- A robot between a cart and a closed aisle thought that it was lost
- Gazebo stayed open in the background after you closed the warehouse or the terminal. Now everything closes in about a second
- Two warehouses at the same time mixed up: wrong pictures, jumps, half the speed. Now every start first closes the old one
- Laptops with two graphics cards used the slow one. Now Gazebo takes the NVIDIA card by itself, and the terminal shows its name
- Computers without a real graphics card start with `graphics:=low` by themselves
- When the Gazebo window crashes, it opens again
- Clicks near the notes in the window did not reach the box behind them
- A slow computer showed "Paused" while the warehouse was running

**Changed**
- The top speed is three times higher: 2.1 m/s. This needs faster motors (gear 19:1 in place of 50:1). Too much at once, for example fast forward and sideways, makes the robot slower, but it keeps its direction
- In the game, the keys start with 0.25 m/s and gently. `+` and `-` change the speed
- The list of the keys stays in the window. H hides it
- The window starts with the normal, free Gazebo camera (key 1). Before, the camera followed the robot all the time. Now that is key 2
- `pixi run ...` is gone, and so is the menu program `play`. The package `wakebot_description` has `/cmd_vel` now, so the robot also works without the warehouse
- The project is called Wakebot Warehouse. The packages begin with `wakebot_`
- `movable_products` in map files is now `movable_boxes`
- `/labels` comes up to 8 times per second

## 0.1.0

The first version: three warehouses, missions, Nav2, SLAM, sound, map maker.
