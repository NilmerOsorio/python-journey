"""Fetch the two versioned Google models into this activity before offline play."""
import os
import tempfile
import urllib.request
from pathlib import Path
from urllib.error import URLError

from config import ROOT

BASE = "https://storage.googleapis.com/mediapipe-models/"
MODELS = {
    "hand_landmarker.task": "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
    "blaze_face_short_range.tflite": "face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite",
}


def download(directory: Path = ROOT / "models") -> None:
    """Publish only complete downloads. A retry preserves existing model files."""
    directory.mkdir(exist_ok=True)
    for name, resource in MODELS.items():
        target = directory / name
        if target.is_file() and target.stat().st_size:
            continue
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
            temporary = Path(tmp.name)
        try:
            with urllib.request.urlopen(BASE + resource, timeout=30) as response:
                data = response.read()
                expected = response.headers.get("Content-Length")
                if not data or (expected is not None and len(data) != int(expected)):
                    raise OSError(f"Incomplete download of {name}.")
            temporary.write_bytes(data)
            os.replace(temporary, target)
            print(f"Installed {name}")
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        download()
    except (OSError, URLError) as error:
        raise SystemExit(f"Model setup failed. Check access to storage.googleapis.com and retry. {error}")
