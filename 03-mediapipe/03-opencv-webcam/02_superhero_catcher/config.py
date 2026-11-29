"""Approved rules first. Geometry, speed and tracking thresholds are provisional."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def user_directory() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "Superhero Catcher"

STARTING_LIVES = 3
POINTS_PER_CATCH = 10
CATCHES_PER_LEVEL = 10
CATCHES_PER_EXTRA_LIFE = 20

WIDTH, HEIGHT = 800, 460
NET_Y, NET_HALF_WIDTH = 382, 64
HERO_RADIUS = 17
BASE_SPEED = 120.0  # Play-area pixels per active second
SPAWN_INTERVAL = 1.25  # Active seconds
MAX_FRAME_GAP = 0.65  # Longer gaps freeze play
HAND_LOSS_GRACE = 0.35  # Active seconds to hold the net after a missed detection
HISTORY_SIZE = 5
INITIAL_HALF_RANGE = {"hand": 0.18, "head": 0.09}  # Fraction of camera width
DETECTION_CONFIDENCE = 0.55
HAND_TRACKING_OVERLAP = 0.5  # Bounding-box overlap for association between frames
MAX_FRAME_BYTES = 250_000
CAMERA_WIDTH = 640
MAX_CAMERA_HEIGHT = 640
