# The robot: 3D model, sizes and parts

![Wakebot, a small robot base with four Mecanum wheels](../docs/media/robot.jpg)

Wakebot is a small indoor robot base with four Mecanum wheels, a lidar, two cameras and a screen. The robot in the simulation has the same shape and the same sizes as this model. Everything here is free to use, also for your own products ([Apache 2.0](../LICENSE)).

## Download

| File | What for |
|---|---|
| [`wakebot.step`](wakebot.step) | The whole robot, 494 parts. Opens in FreeCAD, Fusion, SolidWorks, Onshape and most other CAD programs |
| [`wakebot.stl`](wakebot.stl) | A light 3D view: click on it, and GitHub lets you turn the robot with the mouse |
| [`wakebot.glb`](wakebot.glb) | With colours, for Blender, web pages and presentations |
| [`parts/`](parts) | Every part that you have to make, one STEP file each |
| [`laser/`](laser) | Cut lines (DXF) for the two flat parts: the main deck and the wheel disc, both 4 mm aluminium |
| [`parts_list.csv`](parts_list.csv) | All parts: how many, which material, make or buy |
| [`drawing.pdf`](drawing.pdf) | The sheet below, to print |
| [`../src/wakebot_description`](../src/wakebot_description) | The same robot for ROS 2: URDF, sensors, motors |

## Sizes

![Top, side and front view with all main dimensions in mm](../docs/media/robot_drawing.png)

| | |
|---|---|
| Length x width x height | 388 x 376 x 177 mm |
| Mass | 7.1 kg, calculated from the model, with battery and cables |
| Wheels | 4 Mecanum wheels, 80 mm, 9 rollers each, 2 of each kind |
| Wheelbase, track | 200 mm, 260 mm |
| Ground clearance | 16 mm |
| Front axle | tips 3.8 degrees to each side, so that all four wheels stay on the floor |
| Lidar beam | 166 mm above the floor |
| Front camera, moving camera | 91 mm and 133 mm above the floor |
| Moving camera | turns 90 degrees to each side, tilts from 30 degrees down to 60 degrees up |
| Battery | lithium, 11.1 V, 5000 mAh |

For your own code: wheel radius `0.04` m, half wheelbase + half track `0.23` m.

```
front left   = (vx - vy - 0.23 * wz) / 0.04        rad/s
front right  = (vx + vy + 0.23 * wz) / 0.04
rear left    = (vx + vy - 0.23 * wz) / 0.04
rear right   = (vx - vy + 0.23 * wz) / 0.04
```

## What is inside

![All main parts, pulled apart](../docs/media/robot_exploded.png)

Aluminium frame with four corner blocks, one deck plate that carries the electronics, two bent trays with two motors each, and a tub for the battery. 21 kinds of parts are made (laser, bending, turning, milling), the rest you can buy.

**Motors.** The model shows the room that a 25 mm gear motor with encoder and a 4 mm shaft needs. Which gear you take decides the speed:

| Wheel speed under load | Robot speed |
|---|---|
| 170 rpm | 0.7 m/s |
| 300 rpm | 1.3 m/s |
| 500 rpm | 2.1 m/s, as in the simulation |

Faster gears have less force. Calculate both before you buy.

## Before you build it

Nobody has built this robot yet. The model was checked in the computer only: no part cuts into another one, and the strength of the main parts is estimated. Bought parts are drawn in a simple way, with the sizes of typical products, so measure yours first. The names of companies and products belong to their owners.

**Let someone qualified check the design, the wiring and the battery before you make or switch on anything.** A lithium battery can burn, and a 7 kg robot can hurt fingers and feet.

Did you build one? Please show it to us: open an issue with a picture.
