# Robot Arm

Real-time **cybernetic robot-hand overlay** for your webcam. Robot Arm tracks a
hand with [MediaPipe](https://en.wikipedia.org/wiki/MediaPipe), then draws an
animated mechanical skeleton over it — articulated joints, a pulsing palm
"reactor", inertial lag rings, fingertip motion trails, an estimated robotic
arm, and a glitchy heads-up display — all composited live with
[OpenCV](https://en.wikipedia.org/wiki/OpenCV).


---

## Features

- **21-point hand tracking** via MediaPipe's `HandLandmarker` (video mode).
- **Mechanical overlay**: ringed joints, palm reactor, finger flex arcs, and a
  procedurally estimated forearm/upper-arm with rivets and cross-struts.
- **Motion feel**: exponential landmark smoothing plus a spring-damper inertia
  model so the reactor rings lag and settle as the hand turns.
- **HUD**: live rotation and palm-spread readouts, FPS, a spinning wireframe
  cube, and a periodic glitch effect.
- **Configurable**: every effect can be toggled and every detection threshold
  tuned from the command line — no code edits required.
- **Robust**: the model is cached and downloaded with retries; camera and
  download failures produce clear messages instead of stack traces.

## Requirements

- Python **3.10+**
- A webcam
- The dependencies in `requirements.txt` (OpenCV, MediaPipe, NumPy)

The hand-tracking model (~6 MB) is downloaded automatically on first run and
cached under `~/.cache/robot-arm/` (override with the `ROBOT_ARM_CACHE`
environment variable or the `--model` flag).

## Installation

```sh
git clone https://github.com/sca7r/Robot-arm.git
cd Robot-arm

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

Or install it as a package, which also provides a `robot-arm` command:

```sh
pip install -e .
```

## Usage

```sh
python3 -m robot_arm
# or, if installed as a package:
robot-arm
```

Press **`q`** or **`Esc`** in the window to quit.

### Command-line options

```text
Capture
  --camera N                webcam index (default: 0)
  --width / --height        capture resolution (default: 1280x720)
  --no-mirror               do not horizontally flip the frame

Detection
  --hands N                 max hands to track (default: 1)
  --detection-confidence    min hand-detection confidence (default: 0.5)
  --presence-confidence     min hand-presence confidence (default: 0.5)
  --tracking-confidence     min tracking confidence (default: 0.5)

Effects
  --no-arm                  hide the robotic arm
  --no-hud                  hide the HUD overlay
  --no-scanline             disable the scan line
  --no-trails               disable fingertip trails
  --no-tint                 disable the cyberpunk tint

Model
  --model PATH              path to a hand_landmarker.task file

  --log-level LEVEL         DEBUG | INFO | WARNING | ERROR (default: INFO)
```

Examples:

```sh
robot-arm --camera 1 --no-scanline          # second camera, no scan line
robot-arm --width 640 --height 480          # lighter on slower machines
robot-arm --hands 2 --log-level DEBUG       # track two hands, verbose logs
```

## Project structure

```text
src/robot_arm/
├── config.py      # Config dataclass, colour palette, landmark topology
├── geometry.py    # pure, dependency-free math helpers (unit-tested)
├── drawing.py     # stateless OpenCV drawing primitives
├── hud.py         # heads-up-display overlay
├── tracker.py     # model download + MediaPipe wrapper (context manager)
├── renderer.py    # per-frame animation state + overlay composition
├── app.py         # capture/render loop, error handling, shutdown
└── cli.py         # argparse entry point
tests/
└── test_geometry.py
```

## Development

```sh
pip install -e ".[dev]"   # or: make dev
make test                 # run the unit tests
make lint                 # ruff
make format               # ruff format
```

## Troubleshooting

- **"Could not open camera index 0"** — another app may be using the webcam, or
  the index is wrong. Try `--camera 1`, `--camera 2`, etc.
- **Model download fails** — check your network, or download the model manually
  and point at it with `--model /path/to/hand_landmarker.task`.
- **Low frame rate** — lower the resolution (`--width 640 --height 480`) and/or
  disable effects you don't need (`--no-trails`, `--no-scanline`).

## How it works

Each frame is mirrored, tinted, and passed to MediaPipe, which returns 21
normalized landmarks. Pixel coordinates are exponentially smoothed for a
weighty, mechanical feel, palm rotation drives a spring-damper that gives the
reactor rings their lag, and the renderer layers the arm, bones, joints,
trails and HUD on top before display.

## Further reading

- [Python](https://en.wikipedia.org/wiki/Python_(programming_language))
- [OpenCV](https://en.wikipedia.org/wiki/OpenCV)
- [MediaPipe](https://en.wikipedia.org/wiki/MediaPipe)
- [NumPy](https://en.wikipedia.org/wiki/NumPy)
- [Hand tracking](https://en.wikipedia.org/wiki/Hand_tracking)

## License

Released under the MIT License — see [`LICENSE`](LICENSE).
