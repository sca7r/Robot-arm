"""The capture/render loop, wired together with graceful error handling."""

from __future__ import annotations

import logging
import time

import cv2
import numpy as np

from . import drawing, hud
from .config import Config
from .renderer import OverlayRenderer
from .tracker import HandTracker

logger = logging.getLogger(__name__)


class CameraError(RuntimeError):
    """Raised when the webcam cannot be opened or read."""


class Application:
    """Owns the webcam, tracker and renderer for one tracking session."""

    def __init__(self, config: Config) -> None:
        self._cfg = config
        self._renderer = OverlayRenderer(config)

    def run(self) -> None:
        """Open the camera and run until the user quits or the stream ends."""
        cap = self._open_camera()
        try:
            with HandTracker(self._cfg) as tracker:
                logger.info("Tracking started. Press 'q' (or Esc) in the window to quit.")
                self._loop(cap, tracker)
        finally:
            cap.release()
            cv2.destroyAllWindows()
            logger.info("Shut down cleanly.")

    # -- setup --------------------------------------------------------------

    def _open_camera(self) -> cv2.VideoCapture:
        cap = cv2.VideoCapture(self._cfg.camera_index)
        if not cap.isOpened():
            raise CameraError(
                f"Could not open camera index {self._cfg.camera_index}. "
                "Check that a webcam is connected and not in use by another "
                "application, or try a different --camera index."
            )
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._cfg.frame_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._cfg.frame_height)
        return cap

    # -- main loop ----------------------------------------------------------

    def _loop(self, cap: cv2.VideoCapture, tracker: HandTracker) -> None:
        t = 0.0
        prev = time.monotonic()
        timestamp_ms = 1

        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                logger.warning("Failed to read frame; ending stream.")
                break

            now = time.monotonic()
            dt = now - prev
            prev = now
            t += dt
            timestamp_ms += max(int(dt * 1000), 1)
            dt = min(dt, 0.1)  # clamp to keep inertia stable on hitches

            if self._cfg.mirror:
                frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]

            if self._cfg.cyberpunk_tint:
                self._apply_tint(frame)
            if self._cfg.show_scanline:
                drawing.scanline(frame, t, h, w)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = tracker.detect(rgb, timestamp_ms)

            if result.hand_landmarks:
                lms = result.hand_landmarks[0]
                pts = [(int(lm.x * w), int(lm.y * h)) for lm in lms]
                if len(pts) == 21:
                    fps = 1.0 / max(dt, 1e-9)
                    self._renderer.render(frame, lms, pts, t, dt, fps)
            else:
                self._renderer.reset()
                hud.draw_searching(frame, w)

            cv2.imshow(self._cfg.window_title, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):  # 'q' or Esc
                break

    @staticmethod
    def _apply_tint(frame: np.ndarray) -> None:
        """Darken the frame with a faint blue tint (cyberpunk look)."""
        dark = np.zeros_like(frame)
        dark[:, :, 0] = 5  # faint blue channel
        cv2.addWeighted(frame, 0.70, dark, 0.30, 0, frame)
