# The boxes

Every box has a real size, a real mass and its own number. Use them to design a gripper, to train your camera, or to sort.

| Size | Length x width x height | Mass | Push needed to slide it | Grip force, each finger |
|---|---|---|---|---|
| **S** | 300 x 200 x 150 mm | 1 kg | 4.9 N | 20 N |
| **M** | 400 x 300 x 200 mm | 2 kg | 9.8 N | 39 N |
| **L** | 600 x 400 x 300 mm | 5 kg | 25 N | 98 N |

Length and width follow the 600 x 400 mm grid that real transport boxes use (ISO 3394). So 2 S cover 1 M, 2 M cover 1 L, and 4 L cover one Euro pallet. The masses are our choice: light goods in cardboard.

## Where to find the numbers

- **On the box.** The label shows number, group, size and mass.
- **On the wall.** The board BOX SIZES next to RECEIVING shows all boxes and the robot in the same scale.
- **In the window.** Click on a box.
- **In a file.** Each map has a `products.csv` with one row for each box: number, size, mass, friction, group, place, position. It opens in a spreadsheet and in Python.

## The label

![label](media/label.png)

150 x 100 mm. The black square is an AprilTag (family 36h11, 75 mm wide). OpenCV reads it in three lines (`cv2.aruco.ArucoDetector`). The number of the tag is the number of the box: tag 14 is BOX-014.

The colored letter is the group. **A** is needed often and stands near the road, **C** is needed rarely and stands far away. Real warehouses do this to save time.

How large is the tag in the picture? `pixels = f * 0.075 / distance`. The moving camera has f = 552 at 640 pixels width, so at 0.8 m the tag is 52 pixels wide. OpenCV needs about 20.

## Design a gripper

Two fingers that press from both sides hold a box by friction. Each finger needs

```
F = safety * m * g / (2 * mu)        mu = 0.5 (cardboard), safety = 2
```

For M: 2 * 2 * 9.81 / (2 * 0.5) = 39 N. If the arm also accelerates upwards, use `g + a` instead of `g`.

Room to work: aisles are 1.5 m wide, shelves are 0.45 m deep, 0.13, 0.55 and 0.97 m above the floor, with 0.32 m of free height.

## Boxes that move

Boxes on a shelf are part of the shelf. This is much faster, and most projects only need to see them. These boxes are real, loose objects with mass and friction:

- some in RECEIVING (`movable_boxes` in the [map file](make-a-map.md)) and three in the TESTING AREA
- all boxes at the stops you choose, with real shelves around them: `movable_stops: [A1]`
- every box that you add while the warehouse is open:

```bash
ros2 run wakebot_warehouse add_box M 3 0          # a medium box on the road, 3 m in front of the charger
ros2 run wakebot_warehouse add_box S 6 2.4 90     # turned by 90 degrees
```

**Sorting:** the testing area has three painted fields, A, B and C. In mission 7 of the easy warehouse you push every box into its field. The places of the fields are in `scene.json`.

## Your own sizes

Change `src/wakebot_warehouse/config/boxes.yaml`, then `colcon build`. Shelves, labels, the board, the product list and the physics follow.
