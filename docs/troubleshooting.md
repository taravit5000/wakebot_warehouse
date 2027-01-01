# Troubleshooting

First: close everything with Ctrl+C in its terminal, wait a few seconds, and try again. If it still does not work, look here.

| Problem | Try |
|---|---|
| `ros2: command not found`, `colcon: command not found`, or `Package 'wakebot_warehouse' not found` | This terminal does not know the workspace yet. Go to the `wakebot_warehouse` folder and type `source install/setup.bash`. The very first time: `source setup.bash`, then build |
| "First install Pixi" | Type the line that it shows you, then `source setup.bash` again |
| The download stops | Type `source setup.bash` again. It continues where it stopped |
| The build does not work | Read the last lines. Often the disk is full: you need about 8 GB |
| You moved or renamed the folder | ROS 2 remembers the old place. Delete `build`, `install` and `.pixi`, then start again with `source setup.bash` |
| You want the newest version | `git pull`, then `source setup.bash` and `colcon build`. With a zip: delete the old folder and take the new one. Pixi keeps the big download on your computer, so it does not start again |
| The warehouse closes by itself | Read the lines with ERROR in the terminal. They tell why |
| The window is grey or black | Update your graphics driver. To check that it is the graphics card: `LIBGL_ALWAYS_SOFTWARE=1 ros2 launch wakebot_warehouse easy.launch.py` (slow, but it should work) |
| It is slow | Start with `graphics:=low`. Without a real graphics card this is already on. The note at the top left shows how fast it runs: 100 % means real time. `ros2 run wakebot_warehouse benchmark` tells more |
| A laptop with two graphics cards | Gazebo takes the NVIDIA card by itself. The line "Graphics card" at the start shows which one it uses. If it is the small one: `sudo prime-select nvidia`, then restart the computer |
| No sound | Is the sound of the computer on? Install a player: `sudo apt install pulseaudio-utils` |
| The robot does not move with the arrow keys | That is right: it waits for `/cmd_vel`. Drive with `ros2 run teleop_twist_keyboard teleop_twist_keyboard`, or start the warehouse with `game:=true` |
| `teleop_twist_keyboard` does not move the robot | Click on its terminal, and hold the key down. The robot stops when no new command comes, as a real robot does. Did you type `source install/setup.bash` in this terminal? The Humble version cannot always talk to this robot |
| It is too fast or too slow | In `teleop_twist_keyboard`: **q** faster, **z** slower. Or start it with `--ros-args -p speed:=1.0`. The top speed is 2.1 m/s |
| `ros2 topic pub --once` moves the robot only a little, or not at all | One message is valid for 0.7 seconds. Use `-r 10`, so that it comes 10 times per second |
| Your program runs, but the robot does not move | Is it sending to `/cmd_vel`? `ros2 topic info -v /cmd_vel` shows who sends and who listens |
| I lost the robot in the window | In the list at the right (Entity tree), click with the right button on `wakebot`, then *Move to* or *Follow* |
| The game: the white notes are not there | Press **H**. If they stay away, build again: `colcon build` |
| Two robots, or strange jumps | Two warehouses are open and mix up. Every start closes the old one. If it still happens, this closes every Gazebo on your computer: `pkill -9 -f "gz sim"` |
| RViz shows no map | Wait 20 seconds after the start. Nav2 opens after the warehouse |
| My SLAM map is broken | Don't press **R**: the robot jumps back to the start, and SLAM cannot follow that |
| Somebody else in the room moves my robot | Give every computer another number: `export ROS_DOMAIN_ID=7` (0 to 101), the same in all your terminals |
| A program on another computer does not see the robot | With `setup.bash`, ROS 2 talks only inside this computer. Type `export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET` in every terminal |

Still stuck? Let an AI assistant on your computer look for the reason: [ask-an-ai.md](ask-an-ai.md) tells it what to do. Or open an issue on GitHub, and add the last 50 lines of the terminal.
