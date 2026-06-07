"""Hand detection: model acquisition and a MediaPipe wrapper.

:class:`HandTracker` is a context manager so the underlying landmarker is
always released, and it handles model download robustly (atomic write,
retries, size sanity-check) instead of crashing on a partial download.
"""

from __future__ import annotations

import logging
import os
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from types import TracebackType

import numpy as np

from .config import MODEL_MIN_BYTES, Config

logger = logging.getLogger(__name__)

# Landmark result is duck-typed (each has .x, .y, .z in [0, 1]); we avoid a
# hard import of MediaPipe's internal types so this module stays importable
# for documentation/tests even if heavy deps are unavailable.


def default_model_path() -> Path:
    """Where the model is cached when no explicit path is configured."""
    cache = Path(
        os.environ.get("ROBOT_ARM_CACHE")
        or Path.home() / ".cache" / "robot-arm"
    )
    return cache / "hand_landmarker.task"


def ensure_model(config: Config) -> Path:
    """Return a path to a valid model file, downloading it if necessary."""
    path = Path(config.model_path) if config.model_path else default_model_path()

    if path.exists() and path.stat().st_size >= MODEL_MIN_BYTES:
        logger.debug("Using cached model at %s", path)
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None

    for attempt in range(1, config.download_retries + 1):
        logger.info("Downloading hand-landmarker model (attempt %d/%d)...",
                    attempt, config.download_retries)
        try:
            _download_atomic(config.model_url, path, config.download_timeout)
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            last_error = exc
            logger.warning("Download failed: %s", exc)
            time.sleep(min(2.0 * attempt, 5.0))
            continue

        if path.stat().st_size >= MODEL_MIN_BYTES:
            logger.info("Model ready at %s", path)
            return path

        last_error = RuntimeError(
            f"Downloaded file is too small ({path.stat().st_size} bytes)"
        )
        path.unlink(missing_ok=True)

    raise RuntimeError(
        f"Could not obtain the model after {config.download_retries} attempts: "
        f"{last_error}"
    )


def _download_atomic(url: str, dest: Path, timeout: float) -> None:
    """Download ``url`` to a temp file then atomically move it into place."""
    fd, tmp_name = tempfile.mkstemp(dir=str(dest.parent), suffix=".part")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as out, urllib.request.urlopen(url, timeout=timeout) as resp:
            while chunk := resp.read(64 * 1024):
                out.write(chunk)
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)


class HandTracker:
    """Context-managed wrapper around MediaPipe's HandLandmarker (VIDEO mode)."""

    def __init__(self, config: Config) -> None:
        self._config = config
        self._landmarker = None  # created in __enter__

    def __enter__(self) -> HandTracker:
        # Imported lazily so importing this module never forces MediaPipe to load.
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision as mp_vision

        model_path = ensure_model(self._config)
        options = mp_vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=self._config.num_hands,
            min_hand_detection_confidence=self._config.min_detection_confidence,
            min_hand_presence_confidence=self._config.min_presence_confidence,
            min_tracking_confidence=self._config.min_tracking_confidence,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(options)
        logger.info("Hand tracker initialised (num_hands=%d)", self._config.num_hands)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None

    def detect(self, rgb_frame: np.ndarray, timestamp_ms: int):
        """Run detection on an RGB frame; returns MediaPipe's result object."""
        if self._landmarker is None:
            raise RuntimeError("HandTracker must be used as a context manager")
        import mediapipe as mp

        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        return self._landmarker.detect_for_video(image, timestamp_ms)
