# Check and repair Wakebot Warehouse on this computer

These are instructions for an AI assistant that can use the terminal on this computer, for example Claude Code, Codex, Cursor or Gemini CLI. A person can follow them too.

## Your task

Wakebot Warehouse is a ROS 2 Jazzy and Gazebo Harmonic simulation: a Mecanum robot in a warehouse. It is in this folder. The owner started it here and saw three problems:

1. The system is not stable.
2. When you drag with the mouse to look around the robot, the view has glitches and errors.
3. The notes in the window are not stable.

Find out what happens on **this** computer, repair it, and prove with numbers that it is better. The version in this folder was tested on a computer **without** a graphics card, with Ubuntu 24.04. So look first at everything that is different here: graphics card, driver, screen, Ubuntu 22.04.

## Rules

- Measure first, then repair. Do not guess. For every problem: show it again, find the cause, change one thing, measure again.
- Ask the owner before you use `sudo`, install or update a driver, change the system, or delete something outside this folder.
- Keep the normal ROS 2 commands: `colcon build`, `source install/setup.bash`, `ros2 launch`, `ros2 run`. No new start scripts, no Docker, no other simulator.
- Do not touch the installed ROS 2 Humble. This project brings its own ROS 2 Jazzy with `source setup.bash` (Pixi, in the folder `.pixi`).
- Keep the look: plain printed notes. Small changes, no rewrite.
- Before the first change: `git init && git add -A && git commit -m "before"` if this is not a git repository yet. One commit for every repair.
- Explain in short, simple English. The owner is learning ROS 2.

## Step 1: collect facts

```bash
lsb_release -d; uname -r; echo "session: $XDG_SESSION_TYPE"; nproc; free -h | head -2
nvidia-smi; prime-select query; xrandr | grep "\*"
cd ~/wakebot_warehouse
source setup.bash && colcon build            # the first time this downloads ROS 2 Jazzy, about 1.3 GB
source install/setup.bash
ros2 launch wakebot_warehouse easy.launch.py game:=true 2>&1 | tee ~/wakebot.log
```

`game:=true` opens our own window with notes, views and keys: this is the part with the problems. Without it you get the normal Gazebo window. Is that one also slow or unstable? Then the reason is not in our window code.

While the warehouse is open, in a second terminal (also after `source install/setup.bash`):

```bash
grep "Graphics card" ~/wakebot.log           # should name the NVIDIA card
nvidia-smi                                   # is "ruby" or "gz" in the list? If not, the slow graphics chip does the work
gz topic -e -n 5 -t /warehouse/fps           # pictures per second in the window
ros2 run wakebot_warehouse benchmark         # close the warehouse first. Result in ~/.wakebot/benchmark.md
ps aux | grep "gz sim" | grep -v grep        # exactly two programs: -s (simulation) and -g (window)
```

Then search `~/wakebot.log` for `crashed`, `died`, `Traceback`, `ERROR` and `Segmentation`.

## Step 2: what should be true

All with `game:=true`:

| Check | Good |
|---|---|
| Open and close with X, 10 times | never "crashed" in the log, closed in less than 2 seconds, no program left |
| Press 2 (camera behind the robot), then drag the mouse 300 points to the side, in about 2 seconds | the view turns 60 degrees, and 60 degrees back when you drag back |
| View from picture to picture during this drag | never more than 5 degrees, and no change of direction |
| Pictures per second | 30 or more with `graphics:=balanced` |
| Notes at the left, robot stands still, 1 minute | nothing moves. Only the number "Runs at ... %" may change, once per second |
| Hold Up for 4 seconds | 0.25 m/s, and the robot stops within 10 cm when you let go |
| 10 minutes of driving, all four views (V), all missions (N, P, R) | no error in the log, no frozen window, and the memory of the two `gz sim` programs does not grow |
| Start a second warehouse in another terminal while the first one is open | the first one closes, and only two `gz sim` programs run |
| Normal start without `game:=true`, and `ros2 run teleop_twist_keyboard teleop_twist_keyboard` in a second terminal: hold **i** | the robot drives without a stop in between, and stops about half a second after you let go |
| `colcon test`, then `colcon test-result` | 0 failures |

The window sends its exact view in every picture on the Gazebo topic `/warehouse/camera` (gz.msgs.Pose). Use it to measure, for example with Python (`from gz.transport13 import Node`), while `xdotool` or python-xlib moves the mouse. Do not judge the view only by eye.

## Step 3: what can be different on this computer

Check them in this order. Stop when the numbers of step 2 are good.

1. **Old version or old programs.** Is this the newest zip? Run `colcon build` again. Close every old Gazebo: `pkill -9 -f "gz sim"`. Two warehouses at once mix up: wrong pictures, jumps, half the speed. That happens with a second terminal, and older versions could stay open in the background. Ask the owner if this is possible. The new version closes them at every start (`src/wakebot_description/scripts/close_old`).
2. **Wrong graphics chip** (laptops with two). `gazebo.launch.py` asks `src/wakebot_description/scripts/graphics_card` and then sets `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia` by itself. This could only be tested with a pretended card, so check it: `ros2 run wakebot_description graphics_card`, and `nvidia-smi` while the warehouse is open. If it does not work, tell the owner how to choose NVIDIA for everything (`sudo prime-select nvidia`, then restart).
3. **Wayland.** If the session is `wayland`, try `QT_QPA_PLATFORM=xcb` in front of the command, and the login option "Ubuntu on Xorg".
4. **Driver.** Is the NVIDIA driver loaded, and is it a recommended one (`ubuntu-drivers devices`)? Test with the processor only: `LIBGL_ALWAYS_SOFTWARE=1`. Slow but without glitches means: it is the driver.
5. **Screen.** 4K, scaling that is not 100 or 200 %, two screens with different scaling. Try `QT_SCALE_FACTOR=1` and another window size.
6. **Too slow.** Less than 90 % of real time in `balanced`: try `graphics:=low`. Is the laptop on battery, or hot (`sensors`)? Is the power mode "Performance"?
7. **Window code.** Only when 1 to 6 are fine.

## Where the code is

| File | What it does |
|---|---|
| `src/wakebot_window/src/WarehousePanel.cc` | the mouse (`OnMouse`), the camera behind the robot (`Follow`, `MoveCamera`), the keys (`OnKey`) |
| `src/wakebot_window/src/WarehousePanel.qml` | the notes |
| `src/wakebot_warehouse/scripts/keys` | key presses to robot speed: `SPEED`, `TURN`, `GENTLE` |
| `src/wakebot_description/scripts/drive` | limits and smooths every speed command, `/cmd_vel` to the wheels |
| `src/wakebot_description/launch/gazebo.launch.py` | starts Gazebo and its window |
| `src/wakebot_warehouse/launch/warehouse.launch.py` | starts everything, all options |
| `src/wakebot_warehouse/wakebot_warehouse/sdf.py` | writes the world and the window settings of a map |

`MoveCamera` and the mouse events of the 3D view run in the drawing thread of Gazebo, the notes, the keys and the mouse movement (`QEvent::MouseMove` in `eventFilter`) in the window thread. `mutex_` protects what they share. Gazebo does not fill in `PrevPos()` of a mouse event, and it keeps only 5 events between two pictures. In view 1 (free camera, the normal one) Gazebo's own `InteractiveViewControl` moves the camera, and our code only watches.

Already repaired in this version, so do not search for it again: the view jumped when you dragged (the code trusted `PrevPos()`), the notes jumped when the speed was near 90 %, mission 7 stopped the program `missions` (the wall screen had no small letters), old warehouses stayed open in the background, laptops used the slow graphics chip, the window hung at the end (`RenderWindowItem` of Gazebo waits for its drawing thread) and sometimes crashed at the start (`setenv` and `getenv` in two threads).

## Step 4: report

Give the owner a short table: problem, cause, proof (number before, number after), what you changed. Write down honestly what you could not repair or not test. Then save all changes in one file, so that they can go back to the author:

```bash
git diff $(git rev-list --max-parents=0 HEAD) > ~/wakebot_repairs.patch
```
