"""Overlay rendering with encapsulated animation state.

The original implementation kept smoothing, inertia and trail state in module
globals. :class:`OverlayRenderer` owns that state instead, so multiple
instances never interfere and the loop in :mod:`robot_arm.app` stays clean.
"""

from __future__ import annotations

import collections
from collections import deque

import cv2
import numpy as np

from . import drawing, hud
from .config import (
    FINGER_CHAINS,
    FINGERTIPS,
    KNUCKLES,
    MID_JOINTS,
    PALM_LANDMARKS,
    PALM_WEB,
    WHITE,
    Config,
)
from .geometry import (
    Point,
    angle_degrees,
    clamp,
    distance,
    exponential_smooth,
    shortest_angle_delta,
)


class OverlayRenderer:
    """Draws the full robot-hand overlay for each frame."""

    def __init__(self, config: Config) -> None:
        self._cfg = config
        self._smooth_pts: list[list[int]] | None = None
        self._smooth_wrist: list[int] | None = None
        self._prev_palm_angle: float | None = None
        self._lag_outer_angle = 0.0
        self._lag_outer_vel = 0.0
        self._lag_inner_angle = 0.0
        self._lag_inner_vel = 0.0
        self._tip_trails: dict[int, deque[Point]] = {
            i: collections.deque(maxlen=config.tip_trail_length) for i in FINGERTIPS
        }

    def reset(self) -> None:
        """Forget all smoothing/trail state (call when the hand is lost)."""
        self._smooth_pts = None
        self._smooth_wrist = None
        self._prev_palm_angle = None
        for trail in self._tip_trails.values():
            trail.clear()

    # -- public API ---------------------------------------------------------

    def render(
        self,
        frame: np.ndarray,
        raw_landmarks,
        raw_points: list[Point],
        t: float,
        dt: float,
        fps: float,
    ) -> None:
        """Render the overlay for one detected hand onto ``frame``."""
        h, w = frame.shape[:2]
        pts = self._smooth_landmarks(raw_points)
        self._smooth_wrist_point(raw_points[0])
        self._advance_inertia(pts, t, dt)

        self._draw_skeleton(frame, pts, raw_landmarks, t, w, h)

        if self._cfg.show_hud:
            hud.draw(
                frame,
                rotation=self._rotation(pts),
                palm_data=self._palm_data(pts),
                wrist_x=pts[0][0],
                wrist_y=pts[0][1],
                t=t,
                frame_w=w,
                frame_h=h,
                fps=fps,
            )

    # -- smoothing / inertia ------------------------------------------------

    def _smooth_landmarks(self, raw: list[Point]) -> list[Point]:
        alpha = self._cfg.landmark_smoothing
        if self._smooth_pts is None:
            self._smooth_pts = [list(p) for p in raw]
        else:
            for i in range(len(raw)):
                sp = self._smooth_pts[i]
                sp[0] = int(exponential_smooth(sp[0], raw[i][0], alpha))
                sp[1] = int(exponential_smooth(sp[1], raw[i][1], alpha))
        return [tuple(p) for p in self._smooth_pts]

    def _smooth_wrist_point(self, raw_wrist: Point) -> None:
        alpha = self._cfg.arm_smoothing
        if self._smooth_wrist is None:
            self._smooth_wrist = list(raw_wrist)
        else:
            sw = self._smooth_wrist
            sw[0] = int(exponential_smooth(sw[0], raw_wrist[0], alpha))
            sw[1] = int(exponential_smooth(sw[1], raw_wrist[1], alpha))

    def _advance_inertia(self, pts: list[Point], t: float, dt: float) -> None:
        current = angle_degrees(pts[0], pts[9])
        if self._prev_palm_angle is None:
            self._prev_palm_angle = current
        delta = shortest_angle_delta(self._prev_palm_angle, current)
        self._prev_palm_angle = current

        target_vel = delta / max(dt, 0.001) * 0.6
        self._lag_outer_vel += (target_vel - self._lag_outer_vel) * dt * 3.0
        self._lag_outer_vel *= 0.88
        self._lag_outer_angle += self._lag_outer_vel * dt + t * 25

        self._lag_inner_vel += (target_vel * 1.4 - self._lag_inner_vel) * dt * 6.0
        self._lag_inner_vel *= 0.82
        self._lag_inner_angle += self._lag_inner_vel * dt + t * 55

    # -- composition --------------------------------------------------------

    def _draw_skeleton(self, img, pts, raw_lms, t: float, w: int, h: int) -> None:
        if self._cfg.show_arm and self._smooth_wrist is not None:
            drawing.arm(img, tuple(self._smooth_wrist), w, h, t)

        for chain in FINGER_CHAINS:
            for i in range(len(chain) - 1):
                depth = clamp(1.0 - abs(raw_lms[chain[i]].z) * 2, 0.35, 1.0)
                color = tuple(int(c * depth) for c in WHITE)
                cv2.line(img, pts[chain[i]], pts[chain[i + 1]], color, 1, cv2.LINE_AA)

        for a, b in PALM_WEB:
            cv2.line(img, pts[a], pts[b], (100, 100, 100), 1, cv2.LINE_AA)

        pcx = int(np.mean([pts[i][0] for i in PALM_LANDMARKS]))
        pcy = int(np.mean([pts[i][1] for i in PALM_LANDMARKS]))
        drawing.palm_reactor(img, pcx, pcy, t, self._lag_outer_angle, self._lag_inner_angle)

        if self._cfg.show_trails:
            for tip_id in FINGERTIPS:
                self._tip_trails[tip_id].append(pts[tip_id])
                drawing.tip_trail(img, list(self._tip_trails[tip_id]))

        for base_id, tip_id in zip(KNUCKLES, FINGERTIPS, strict=False):
            depth = clamp(1.0 - abs(raw_lms[base_id].z) * 2, 0.0, 1.0)
            drawing.finger_flex_arc(img, pts[base_id], pts[tip_id], depth)

        for i, (x, y) in enumerate(pts):
            depth = clamp(1.0 - abs(raw_lms[i].z) * 2.5, 0.3, 1.0)
            scale = 0.7 + 0.3 * depth
            if i in FINGERTIPS:
                drawing.mech_joint(img, x, y, size=int(15 * scale), t=t + i * 0.3, depth=depth)
            elif i in KNUCKLES:
                drawing.mech_joint(img, x, y, size=int(12 * scale), t=t + i * 0.2, depth=depth)
            elif i in MID_JOINTS:
                drawing.small_joint(img, x, y, size=int(7 * scale), t=t + i * 0.15, depth=depth)

    # -- readouts -----------------------------------------------------------

    @staticmethod
    def _rotation(pts: list[Point]) -> int:
        return int(angle_degrees(pts[0], pts[9]))

    @staticmethod
    def _palm_data(pts: list[Point]) -> float:
        spread = np.mean([distance(pts[i], pts[0]) for i in FINGERTIPS])
        base = max(distance(pts[0], pts[9]), 1.0)
        return float(np.clip(spread / (base * 2.5) * 100, 0, 100))
