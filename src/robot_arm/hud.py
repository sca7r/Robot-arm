"""Heads-up-display overlay: rotation readout, palm-data panel, FPS, status."""

from __future__ import annotations

import math

import cv2
import numpy as np

from .config import BLUE_GRID, DIM, ORANGE, ORANGE_DARK, WHITE


def _cube(img: np.ndarray, ox: int, oy: int, t: float) -> None:
    """A small wireframe cube spinning in faux-isometric projection."""
    rad = math.radians((t * 38) % 360)
    ca, sa = math.cos(rad), math.sin(rad)
    s = 28

    def iso(x: float, y: float, z: float) -> tuple[int, int]:
        rx, rz = x * ca - z * sa, x * sa + z * ca
        return ox + int((rx - rz) * s * 0.55), oy + int(-y * s + (rx + rz) * s * 0.28)

    v = [
        iso(-1, -1, -1), iso(1, -1, -1), iso(1, 1, -1), iso(-1, 1, -1),
        iso(-1, -1, 1), iso(1, -1, 1), iso(1, 1, 1), iso(-1, 1, 1),
    ]
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6),
        (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    for a, b in edges:
        cv2.line(img, v[a], v[b], ORANGE, 1, cv2.LINE_AA)


def _grid(img: np.ndarray, ox: int, oy: int) -> None:
    """A small decorative grid."""
    sp, cols, rows = 20, 5, 3
    for r in range(rows + 1):
        y = oy + r * (sp // 2)
        cv2.line(img, (ox, y), (ox + cols * sp, y), BLUE_GRID, 1, cv2.LINE_AA)
    for c in range(cols + 1):
        x = ox + c * sp
        cv2.line(img, (x, oy), (x, oy + rows * (sp // 2)), BLUE_GRID, 1, cv2.LINE_AA)


def draw(
    img: np.ndarray,
    *,
    rotation: int,
    palm_data: float,
    wrist_x: int,
    wrist_y: int,
    t: float,
    frame_w: int,
    frame_h: int,
    fps: float,
) -> None:
    """Render the full HUD onto ``img``."""
    tx = max(10, wrist_x - 40)
    ty = min(frame_h - 100, wrist_y + 55)

    glitch = math.sin(t * 23) * math.sin(t * 7) > 0.85
    rng = np.random.default_rng()
    rotation_display = rotation + (int(rng.integers(-3, 4)) if glitch else 0)

    cv2.putText(img, f"^  rotation  {rotation_display}", (tx, ty),
                cv2.FONT_HERSHEY_SIMPLEX, 0.62, WHITE, 1, cv2.LINE_AA)

    bx, by, bw, bh = tx - 4, ty + 10, 162, 72
    overlay = img.copy()
    cv2.rectangle(overlay, (bx, by), (bx + bw, by + bh), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.58, img, 0.42, 0, img)
    cv2.rectangle(img, (bx, by), (bx + bw, by + bh), ORANGE, 2, cv2.LINE_AA)
    cv2.rectangle(img, (bx + 3, by + 3), (bx + bw - 3, by + bh - 3), ORANGE_DARK, 1, cv2.LINE_AA)

    cv2.putText(img, "palm data::", (bx + 7, by + 23),
                cv2.FONT_HERSHEY_SIMPLEX, 0.46, ORANGE, 1, cv2.LINE_AA)
    cv2.putText(img, f":{palm_data:05.1f}%", (bx + 7, by + 58),
                cv2.FONT_HERSHEY_DUPLEX, 0.82, ORANGE, 2, cv2.LINE_AA)

    if glitch:
        cv2.putText(img, f":{palm_data:05.1f}%",
                    (bx + 7 + int(rng.integers(-4, 5)), by + 58),
                    cv2.FONT_HERSHEY_DUPLEX, 0.82, (30, 30, 200), 1, cv2.LINE_AA)

    _cube(img, bx - 60, by + 36, t)
    _grid(img, bx - 80, by + 76)

    cv2.putText(img, "[ TRACKING ACTIVE ]", (frame_w - 210, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, ORANGE, 1, cv2.LINE_AA)
    cv2.putText(img, f"FPS {fps:.0f}", (frame_w - 90, 45),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, DIM, 1, cv2.LINE_AA)


def draw_searching(img: np.ndarray, frame_w: int) -> None:
    """Overlay shown when no hand is detected."""
    cv2.putText(img, "[ SCANNING FOR HAND... ]", (30, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, DIM, 1, cv2.LINE_AA)
    cv2.putText(img, "[ TRACKING ACTIVE ]", (frame_w - 210, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, ORANGE, 1, cv2.LINE_AA)
