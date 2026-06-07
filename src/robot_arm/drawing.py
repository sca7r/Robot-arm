"""Stateless OpenCV drawing primitives.

Every function here takes the target image as its first argument and mutates
it in place. None of them hold state; per-frame animation state lives in
:mod:`robot_arm.renderer`.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from .config import WHITE, WHITE_40, WHITE_80
from .geometry import Point

__all__ = [
    "glowing_line",
    "mech_joint",
    "small_joint",
    "palm_reactor",
    "arm",
    "finger_flex_arc",
    "tip_trail",
    "scanline",
]


def _scale(color: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    """Multiply a colour by ``factor`` and clamp to a valid 0-255 triple."""
    return tuple(int(max(0, min(255, c * factor))) for c in color)  # type: ignore[return-value]


def glowing_line(
    img: np.ndarray,
    p1: Point,
    p2: Point,
    color: tuple[int, int, int],
    thickness: int = 1,
    alpha: float = 1.0,
) -> None:
    """Draw a line with a soft bloom: thick + dim under thin + bright."""
    if alpha <= 0:
        return
    cv2.line(img, p1, p2, _scale(color, 0.3 * alpha), thickness + 4, cv2.LINE_AA)
    cv2.line(img, p1, p2, _scale(color, alpha), thickness, cv2.LINE_AA)


def mech_joint(
    img: np.ndarray, cx: int, cy: int, size: int = 16, t: float = 0.0, depth: float = 1.0
) -> None:
    """A full mechanical joint: nested rings, spinning arc, spokes, centre dot."""
    alpha = max(0.3, depth)
    r_out, r_mid, r_in = int(size), int(size * 0.7), int(size * 0.42)
    r_dot = max(2, int(size * 0.22))
    c = _scale(WHITE, alpha)

    cv2.circle(img, (cx, cy), r_out, c, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), r_mid, c, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), r_in, c, 1, cv2.LINE_AA)

    arc_start = int((t * 140 + cx) % 360)
    cv2.ellipse(
        img, (cx, cy), (r_mid, r_mid), arc_start, 10, 80,
        _scale(WHITE, min(1.0, alpha * 1.2)), 2, cv2.LINE_AA,
    )

    for deg in (0, 90, 180, 270):
        a = math.radians(deg + t * 20)
        x1, y1 = int(cx + (r_out - 2) * math.cos(a)), int(cy + (r_out - 2) * math.sin(a))
        x2, y2 = int(cx + (r_out + 6) * math.cos(a)), int(cy + (r_out + 6) * math.sin(a))
        cv2.line(img, (x1, y1), (x2, y2), c, 1, cv2.LINE_AA)

    cv2.circle(img, (cx, cy), r_dot, c, -1, cv2.LINE_AA)


def small_joint(
    img: np.ndarray, cx: int, cy: int, size: int = 7, t: float = 0.0, depth: float = 1.0
) -> None:
    """A lightweight joint marker for mid-finger landmarks."""
    alpha = max(0.3, depth)
    c = _scale(WHITE, alpha)
    cv2.circle(img, (cx, cy), size, c, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), max(2, size - 3), c, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), 2, c, -1, cv2.LINE_AA)
    arc_s = int((t * 180 + cy) % 360)
    cv2.ellipse(img, (cx, cy), (size, size), arc_s, 0, 60, c, 1, cv2.LINE_AA)


def palm_reactor(
    img: np.ndarray, cx: int, cy: int, t: float, lag_outer: float, lag_inner: float
) -> None:
    """The animated "reactor" disc centred on the palm."""
    pulse = 1.0 + 0.12 * math.sin(t * 4.0)
    base = int(52 * pulse)
    rings = [
        base, int(base * 0.84), int(base * 0.68),
        int(base * 0.52), int(base * 0.36), int(base * 0.20),
    ]

    for i, r in enumerate(rings):
        cv2.circle(img, (cx, cy), r, _scale(WHITE, 0.7 + 0.3 * (i / len(rings))), 1, cv2.LINE_AA)

    # Lagging outer arcs (inertia).
    for offset in (0, 180):
        cv2.ellipse(img, (cx, cy), (rings[0] + 8, rings[0] + 8),
                    (int(lag_outer) + offset) % 360, 0, 75, WHITE, 2, cv2.LINE_AA)
    for offset in (0, 180):
        cv2.ellipse(img, (cx, cy), (rings[1] + 5, rings[1] + 5),
                    (int(lag_inner) + offset) % 360, 0, 50, WHITE_80, 1, cv2.LINE_AA)

    fast = int((t * 160) % 360)
    cv2.ellipse(img, (cx, cy), (rings[2], rings[2]), fast, 0, 60, WHITE, 2, cv2.LINE_AA)
    cv2.ellipse(img, (cx, cy), (rings[2], rings[2]), fast + 180, 0, 60, WHITE, 2, cv2.LINE_AA)

    slow = int((360 - t * 90) % 360)
    cv2.ellipse(img, (cx, cy), (rings[3], rings[3]), slow, 0, 45, WHITE_80, 1, cv2.LINE_AA)

    for i in range(12):
        a = math.radians(i * 30 + t * 18)
        cv2.line(
            img,
            (int(cx + rings[0] * math.cos(a)), int(cy + rings[0] * math.sin(a))),
            (int(cx + (rings[0] + 10) * math.cos(a)), int(cy + (rings[0] + 10) * math.sin(a))),
            WHITE, 1, cv2.LINE_AA,
        )

    for a_deg in range(0, 180, 22):
        a = math.radians(a_deg + t * 15)
        r_in = rings[4]
        cv2.line(
            img,
            (int(cx - r_in * math.cos(a)), int(cy - r_in * math.sin(a))),
            (int(cx + r_in * math.cos(a)), int(cy + r_in * math.sin(a))),
            WHITE, 1, cv2.LINE_AA,
        )

    pulse_r = int(6 + 3 * math.sin(t * 6))
    cv2.circle(img, (cx, cy), pulse_r, WHITE, -1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), pulse_r + 4, WHITE_40, 1, cv2.LINE_AA)


def _arm_segment(
    img: np.ndarray, p1: Point, p2: Point, width: int, t: float
) -> None:
    """A dual-rail mechanical strut between two joints."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = max(math.hypot(dx, dy), 1.0)
    nx, ny = -dy / length, dx / length
    hw = width // 2

    def offset(px: float, py: float, sign: int) -> Point:
        return int(px + nx * hw * sign), int(py + ny * hw * sign)

    cv2.line(img, offset(*p1, 1), offset(*p2, 1), WHITE_80, 1, cv2.LINE_AA)
    cv2.line(img, offset(*p1, -1), offset(*p2, -1), WHITE_80, 1, cv2.LINE_AA)
    cv2.line(img, p1, p2, WHITE_40, 1, cv2.LINE_AA)

    struts = max(2, int(length / 28))
    for i in range(1, struts):
        frac = i / struts
        mx, my = int(p1[0] + dx * frac), int(p1[1] + dy * frac)
        cv2.line(img, offset(mx, my, 1), offset(mx, my, -1), WHITE_40, 1, cv2.LINE_AA)

    for i in range(struts + 1):
        frac = i / max(struts, 1)
        mx, my = p1[0] + dx * frac, p1[1] + dy * frac
        for sign in (1, -1):
            cv2.circle(img, offset(mx, my, sign), 2, WHITE_80, -1, cv2.LINE_AA)


def _arm_joint(img: np.ndarray, cx: int, cy: int, r: int, t: float) -> None:
    """A large elbow/shoulder joint."""
    cv2.circle(img, (cx, cy), r, WHITE_80, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), r - 5, WHITE_40, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), 5, WHITE_80, -1, cv2.LINE_AA)
    arc_s = int((t * 80 + cx) % 360)
    cv2.ellipse(img, (cx, cy), (r, r), arc_s, 0, 90, WHITE_80, 2, cv2.LINE_AA)
    for deg in (0, 90, 180, 270):
        a = math.radians(deg)
        cv2.line(
            img,
            (int(cx + (r - 3) * math.cos(a)), int(cy + (r - 3) * math.sin(a))),
            (int(cx + (r + 7) * math.cos(a)), int(cy + (r + 7) * math.sin(a))),
            WHITE_80, 1, cv2.LINE_AA,
        )


def arm(img: np.ndarray, wrist: Point, frame_w: int, frame_h: int, t: float) -> None:
    """Estimate elbow/shoulder from the wrist and draw a robotic arm."""
    wx, wy = wrist
    elbow_x = int(wx + (frame_w * 0.5 - wx) * 0.18)
    elbow_y = min(frame_h - 20, wy + int(frame_h * 0.22))
    shoulder_x = int(frame_w * 0.5)
    shoulder_y = min(frame_h - 10, wy + int(frame_h * 0.42))

    _arm_segment(img, (wx, wy), (elbow_x, elbow_y), width=14, t=t)
    _arm_segment(img, (elbow_x, elbow_y), (shoulder_x, shoulder_y), width=18, t=t)
    _arm_joint(img, elbow_x, elbow_y, r=20, t=t)
    if shoulder_y < frame_h - 15:
        _arm_joint(img, shoulder_x, shoulder_y, r=26, t=t)


def finger_flex_arc(img: np.ndarray, base: Point, tip: Point, depth: float = 1.0) -> None:
    """A small arc at a finger base hinting at its curl."""
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    length = max(math.hypot(dx, dy), 1.0)
    r = int(length * 0.33)
    if r < 5:
        return
    angle = math.degrees(math.atan2(dy, dx))
    c = _scale(WHITE_40, max(0.2, depth * 0.6))
    cv2.ellipse(img, base, (r, r), angle, -30, 30, c, 1, cv2.LINE_AA)


def tip_trail(img: np.ndarray, trail: list[Point], color: tuple[int, int, int] = WHITE) -> None:
    """Fade-out motion trail behind a fingertip."""
    n = len(trail)
    for i in range(1, n):
        alpha = i / n
        cv2.line(img, trail[i - 1], trail[i], _scale(color, alpha * 0.6),
                 max(1, int(alpha * 3)), cv2.LINE_AA)


def scanline(img: np.ndarray, t: float, height: int, width: int) -> None:
    """A subtle horizontal scan line sweeping down the frame.

    Only the affected band is blended, avoiding a full-frame allocation
    every frame (the original copied the whole image each call).
    """
    y = int((t * 120) % height)
    y0, y1 = max(0, y - 1), min(height, y + 2)
    band = img[y0:y1, :]
    cv2.addWeighted(band, 0.6, np.full_like(band, 30), 0.4, 0, band)
