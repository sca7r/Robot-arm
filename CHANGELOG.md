# Changelog

All notable changes to this project are documented here. The format is based
on [Keep a Changelog](https://keepachangelog.com/).

## [1.0.0]

### Added
- Modular `robot_arm` package (config, geometry, drawing, hud, tracker,
  renderer, app, cli) replacing the single-file script.
- Typed `Config` dataclass with validation and a full `argparse` CLI,
  including toggles for the arm, HUD, scan line, trails and tint.
- Robust model acquisition: cached download with atomic writes, retries,
  timeout and a size sanity-check.
- Structured logging and graceful handling of camera and download failures.
- Context-managed `HandTracker` so the MediaPipe landmarker is always closed.
- Unit tests for the pure geometry helpers; `pyproject.toml`, `Makefile`,
  `.gitignore` and pinned requirements.

### Changed
- Animation state (smoothing, inertia, fingertip trails) moved out of module
  globals into `OverlayRenderer`.
- Scan-line effect now blends only the affected band instead of allocating a
  full-frame buffer every frame.

### Removed
- Runtime `pip install` of dependencies; dependencies are now declared.
- Dead code (`draw_depth_indicator`, unused velocity parameters).
