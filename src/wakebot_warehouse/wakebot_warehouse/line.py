"""Uses the blue line to correct the position of the robot. No ROS in here.

1. Take the blue pixels of the front camera and calculate where they are on the floor.
2. Compare them with the map of the line.
3. Move and turn the estimated position a little, so that they fit better (one step of ICP).
"""

import math

import cv2
import numpy as np

CAMERA_X, CAMERA_Z, FOCAL = (
    0.178,
    0.091,
    0.722,
)  # metres in front of the robot, height, focal length in picture widths


def blue_on_floor(picture, far=1.3):
    """Blue pixels as points on the floor: x forward, y left, from the robot centre."""
    h, w = picture.shape[:2]
    f, step = FOCAL * w, max(2, w // 107)
    top = int(h / 2 + f * CAMERA_Z / far)
    hsv = cv2.cvtColor(picture[top::step, ::step], cv2.COLOR_RGB2HSV)
    v, u = np.nonzero(cv2.inRange(hsv, (100, 150, 40), (118, 255, 255)))
    v, u = top + v * step, u * step
    d = f * CAMERA_Z / (v + 0.5 - h / 2)
    return np.stack([CAMERA_X + d, -(u + 0.5 - w / 2) / f * d], 1)


def segments(scene):
    """The line and the stop marks of a map as short straight pieces: x1, y1, x2, y2."""
    s = [(*a, *b) for q in scene["lines"] for a, b in zip(q["points"], q["points"][1:])]
    return np.array(s + [(x - 0.11, y, x + 0.11, y) for x, y, _ in scene["stops"].values()])


def correct(pose, points, seg, reach=0.15, trust=0.5):
    """Better pose (x, y, yaw) from floor points in the robot frame, and how many points helped."""
    if len(points) < 25:
        return pose, 0
    x, y, yaw = pose
    c, s = math.cos(yaw), math.sin(yaw)
    P = points @ np.array([[c, s], [-s, c]]) + [x, y]
    a, b = seg[:, :2], seg[:, 2:] - seg[:, :2]
    t = np.clip(((P[:, None] - a) * b).sum(2) / (b * b).sum(1), 0, 1)
    D = P[:, None] - (a + t[..., None] * b)
    L = np.hypot(D[..., 0], D[..., 1])
    k = L.argmin(1)
    i = np.arange(len(P))
    ok = L[i, k] < reach
    if ok.sum() < 25:
        return pose, 0
    n = np.stack([-b[k, 1], b[k, 0]], 1) / np.hypot(b[k, 0], b[k, 1])[:, None]
    r = (D[i, k] * n).sum(1)[ok]
    n, q = n[ok], P[ok] - [x, y]
    r = np.sign(r) * np.maximum(0, np.abs(r) - 0.03)  # the line is 6 cm wide
    J = np.stack([n[:, 0], n[:, 1], n[:, 1] * q[:, 0] - n[:, 0] * q[:, 1]], 1)
    m = len(r)
    d = np.linalg.solve(J.T @ J / m + np.diag([0.004, 0.004, 0.002]), -J.T @ r / m) * trust
    return (x + d[0], y + d[1], yaw + d[2]), int(ok.sum())
