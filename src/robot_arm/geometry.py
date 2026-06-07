"""Pure geometric helpers.

This module is intentionally free of any third-party dependency (no OpenCV,
no NumPy) so it can be unit-tested in isolation and reused anywhere.
"""

from __future__ import annotations

import math

Point = tuple[int, int]


def lerp(a: float, b: float, t: float) -> float:
    """Linearly interpolate between ``a`` and ``b`` by factor ``t``."""
    return a + (b - a) * t


def lerp_point(a: Point, b: Point, t: float) -> Point:
    """Linearly interpolate between two integer points."""
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
    )


def distance(a: Point, b: Point) -> float:
    """Euclidean distance between two points."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def angle_degrees(origin: Point, target: Point) -> float:
    """Angle of the vector ``origin -> target`` in degrees, in ``[0, 360)``.

    The Y axis is inverted (screen coordinates grow downward) so that a hand
    pointing "up" yields ~90 degrees, matching intuitive orientation.
    """
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    return math.degrees(math.atan2(-dy, dx)) % 360.0


def shortest_angle_delta(previous: float, current: float) -> float:
    """Return the signed shortest angular difference, wrapping at +/-180."""
    delta = current - previous
    if delta > 180.0:
        delta -= 360.0
    elif delta < -180.0:
        delta += 360.0
    return delta


def clamp(value: float, low: float, high: float) -> float:
    """Constrain ``value`` to the inclusive range ``[low, high]``."""
    return max(low, min(high, value))


def exponential_smooth(previous: float, target: float, alpha: float) -> float:
    """One step of exponential smoothing.

    ``alpha`` in ``[0, 1]``; lower values produce more lag/smoothing.
    """
    return previous * (1.0 - alpha) + target * alpha
