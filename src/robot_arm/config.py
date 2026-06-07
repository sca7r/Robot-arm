"""Configuration, colour palette and hand-landmark topology constants.

All tunable behaviour lives here so the rest of the package contains no
magic numbers. :class:`Config` is built from CLI arguments in
:mod:`robot_arm.cli`.
"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Colour palette (BGR, because OpenCV uses BGR ordering)
# ---------------------------------------------------------------------------
WHITE = (255, 255, 255)
WHITE_80 = (200, 200, 200)
WHITE_40 = (100, 100, 100)
ORANGE = (30, 70, 255)          # orange-red accent (HUD)
ORANGE_DARK = (10, 40, 180)
BLUE_GRID = (200, 110, 20)
CYAN = (255, 220, 80)
DIM = (80, 80, 80)

# ---------------------------------------------------------------------------
# MediaPipe hand-landmark topology (21-point model)
# ---------------------------------------------------------------------------
# Five kinematic chains from the wrist to each fingertip.
FINGER_CHAINS: tuple[tuple[int, ...], ...] = (
    (0, 1, 2, 3, 4),       # thumb
    (0, 5, 6, 7, 8),       # index
    (0, 9, 10, 11, 12),    # middle
    (0, 13, 14, 15, 16),   # ring
    (0, 17, 18, 19, 20),   # pinky
)
PALM_LANDMARKS = (0, 1, 5, 9, 13, 17)
FINGERTIPS = (4, 8, 12, 16, 20)
KNUCKLES = (1, 5, 9, 13, 17)
MID_JOINTS = (2, 3, 6, 7, 10, 11, 14, 15, 18, 19)
PALM_WEB = ((1, 5), (5, 9), (9, 13), (13, 17), (0, 1), (0, 17))

# Default download location for the MediaPipe hand-landmarker model.
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/latest/hand_landmarker.task"
)
# The float16 model is ~6 MB; anything far smaller indicates a bad download.
MODEL_MIN_BYTES = 1_000_000


@dataclass(slots=True)
class Config:
    """Runtime configuration for the tracker application."""

    # Capture / display
    camera_index: int = 1
    frame_width: int = 1280
    frame_height: int = 720
    window_title: str = "Robot Arm Hand Tracker"

    # Detection
    num_hands: int = 2
    min_detection_confidence: float = 0.5
    min_presence_confidence: float = 0.5
    min_tracking_confidence: float = 0.5

    # Smoothing / inertia (lower alpha = more lag)
    landmark_smoothing: float = 0.35
    arm_smoothing: float = 0.25
    tip_trail_length: int = 12

    # Visual effect toggles
    show_arm: bool = True
    show_hud: bool = True
    show_scanline: bool = True
    show_trails: bool = True
    cyberpunk_tint: bool = True

    # Model
    model_url: str = MODEL_URL
    model_path: str | None = None       # resolved lazily if left as None
    download_timeout: float = 60.0
    download_retries: int = 3

    # Misc
    mirror: bool = True
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        if not 0.0 <= self.landmark_smoothing <= 1.0:
            raise ValueError("landmark_smoothing must be in [0, 1]")
        if not 0.0 <= self.arm_smoothing <= 1.0:
            raise ValueError("arm_smoothing must be in [0, 1]")
        if self.num_hands < 1:
            raise ValueError("num_hands must be >= 1")
        if self.tip_trail_length < 1:
            raise ValueError("tip_trail_length must be >= 1")
        for name in (
            "min_detection_confidence",
            "min_presence_confidence",
            "min_tracking_confidence",
        ):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")
