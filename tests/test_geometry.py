"""Tests for the dependency-free geometry helpers."""

from __future__ import annotations

import pytest

from robot_arm import geometry as g


def test_lerp_endpoints_and_midpoint():
    assert g.lerp(0, 10, 0) == 0
    assert g.lerp(0, 10, 1) == 10
    assert g.lerp(0, 10, 0.5) == 5


def test_lerp_point_rounds_to_int():
    assert g.lerp_point((0, 0), (10, 20), 0.5) == (5, 10)


def test_distance():
    assert g.distance((0, 0), (3, 4)) == pytest.approx(5.0)


@pytest.mark.parametrize(
    "origin,target,expected",
    [
        ((0, 0), (1, 0), 0.0),     # pointing right
        ((0, 0), (0, -1), 90.0),   # pointing up (y inverted)
        ((0, 0), (-1, 0), 180.0),  # pointing left
        ((0, 0), (0, 1), 270.0),   # pointing down
    ],
)
def test_angle_degrees(origin, target, expected):
    assert g.angle_degrees(origin, target) == pytest.approx(expected)


def test_angle_in_range():
    for tx in range(-5, 6):
        for ty in range(-5, 6):
            if (tx, ty) == (0, 0):
                continue
            a = g.angle_degrees((0, 0), (tx, ty))
            assert 0.0 <= a < 360.0


@pytest.mark.parametrize(
    "prev,curr,expected",
    [
        (10, 20, 10),
        (350, 10, 20),    # wrap forward
        (10, 350, -20),   # wrap backward
        (0, 180, 180),
    ],
)
def test_shortest_angle_delta(prev, curr, expected):
    assert g.shortest_angle_delta(prev, curr) == pytest.approx(expected)


def test_clamp():
    assert g.clamp(5, 0, 10) == 5
    assert g.clamp(-1, 0, 10) == 0
    assert g.clamp(11, 0, 10) == 10


def test_exponential_smooth_bounds():
    assert g.exponential_smooth(0, 10, 0) == 0     # alpha 0 -> no movement
    assert g.exponential_smooth(0, 10, 1) == 10    # alpha 1 -> jump to target
    mid = g.exponential_smooth(0, 10, 0.5)
    assert 0 < mid < 10
