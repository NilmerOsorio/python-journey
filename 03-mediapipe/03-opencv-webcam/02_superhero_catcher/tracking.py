"""One MediaPipe adapter per browser connection. No captured image is written to disk."""
import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from config import (CAMERA_WIDTH, DETECTION_CONFIDENCE, HAND_TRACKING_OVERLAP,
                    MAX_CAMERA_HEIGHT, MAX_FRAME_BYTES, ROOT)

MODEL_NAMES = {"hand": "hand_landmarker.task", "head": "blaze_face_short_range.tflite"}
PALM_LANDMARKS = (0, 5, 9, 13, 17)  # Wrist and four knuckles
NOSE_TIP = 2


def decode_frame(payload: bytes) -> np.ndarray:
    """Decode the browser's JPEG directly into a contiguous RGB array."""
    if not payload or len(payload) > MAX_FRAME_BYTES or payload[:2] != b"\xff\xd8":
        raise ValueError("Invalid camera frame. Check the camera and try again.")
    try:
        bgr = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error as error:
        raise ValueError("The camera frame could not be decoded. Try enabling the camera again.") from error
    if bgr is None or bgr.shape[1] > CAMERA_WIDTH or bgr.shape[0] > MAX_CAMERA_HEIGHT:
        raise ValueError("Camera frame size or format is unsupported.")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


class Tracker:
    def __init__(self, method: str, models: Path = ROOT / "models") -> None:
        model = models / MODEL_NAMES[method]
        if not model.is_file():
            remedy = ("Obtain a fresh copy of the game." if getattr(sys, "frozen", False)
                      else "Run python setup_models.py.")
            raise FileNotFoundError(f"Missing {model.name}. {remedy}")
        base = python.BaseOptions(model_asset_path=str(model))
        self.method = method
        self.last_ms = -1
        if method == "hand":
            options = vision.HandLandmarkerOptions(
                base_options=base, running_mode=vision.RunningMode.VIDEO, num_hands=2,
                min_hand_detection_confidence=DETECTION_CONFIDENCE,
                min_hand_presence_confidence=DETECTION_CONFIDENCE,
                min_tracking_confidence=HAND_TRACKING_OVERLAP,
            )
            self.detector = vision.HandLandmarker.create_from_options(options)
        else:
            face_options = vision.FaceDetectorOptions(
                base_options=base, running_mode=vision.RunningMode.VIDEO,
                min_detection_confidence=DETECTION_CONFIDENCE,
            )
            self.detector = vision.FaceDetector.create_from_options(face_options)

    def position(self, rgb: np.ndarray, now: float) -> float | None:
        """Both modes produce one mirror-space x value or None for ambiguous/lost input."""
        self.last_ms = max(self.last_ms + 1, int(now * 1000))
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.detector.detect_for_video(image, self.last_ms)
        if self.method == "hand":
            if len(result.hand_landmarks) != 1:
                return None
            hand = result.hand_landmarks[0]
            x = sum(hand[i].x for i in PALM_LANDMARKS) / len(PALM_LANDMARKS)
        else:
            if len(result.detections) != 1:
                return None
            x = result.detections[0].keypoints[NOSE_TIP].x
        return 1.0 - x

    def close(self) -> None:
        self.detector.close()
