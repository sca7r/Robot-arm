"""Command-line entry point: parse arguments, build a Config, run the app."""

from __future__ import annotations

import argparse
import logging
import sys

from .app import Application, CameraError
from .config import Config


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="robot-arm",
        description="Real-time cybernetic robot-hand overlay using your webcam.",
    )
    cap = p.add_argument_group("capture")
    cap.add_argument("--camera", type=int, default=0, metavar="N",
                     help="webcam index (default: 0)")
    cap.add_argument("--width", type=int, default=1280, help="capture width")
    cap.add_argument("--height", type=int, default=720, help="capture height")
    cap.add_argument("--no-mirror", action="store_true",
                     help="do not horizontally flip the frame")

    det = p.add_argument_group("detection")
    det.add_argument("--hands", type=int, default=1, help="max hands to track")
    det.add_argument("--detection-confidence", type=float, default=0.5)
    det.add_argument("--presence-confidence", type=float, default=0.5)
    det.add_argument("--tracking-confidence", type=float, default=0.5)

    fx = p.add_argument_group("effects")
    fx.add_argument("--no-arm", action="store_true", help="hide the robotic arm")
    fx.add_argument("--no-hud", action="store_true", help="hide the HUD overlay")
    fx.add_argument("--no-scanline", action="store_true", help="disable the scan line")
    fx.add_argument("--no-trails", action="store_true", help="disable fingertip trails")
    fx.add_argument("--no-tint", action="store_true", help="disable the cyberpunk tint")

    mdl = p.add_argument_group("model")
    mdl.add_argument("--model", type=str, default=None, metavar="PATH",
                     help="path to a hand_landmarker.task file (downloaded if absent)")

    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                   help="logging verbosity (default: INFO)")
    return p


def config_from_args(args: argparse.Namespace) -> Config:
    return Config(
        camera_index=args.camera,
        frame_width=args.width,
        frame_height=args.height,
        mirror=not args.no_mirror,
        num_hands=args.hands,
        min_detection_confidence=args.detection_confidence,
        min_presence_confidence=args.presence_confidence,
        min_tracking_confidence=args.tracking_confidence,
        show_arm=not args.no_arm,
        show_hud=not args.no_hud,
        show_scanline=not args.no_scanline,
        show_trails=not args.no_trails,
        cyberpunk_tint=not args.no_tint,
        model_path=args.model,
        log_level=args.log_level,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        config = config_from_args(args)
    except ValueError as exc:
        print(f"error: invalid configuration: {exc}", file=sys.stderr)
        return 2

    try:
        Application(config).run()
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Interrupted by user.")
        return 130
    except CameraError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
