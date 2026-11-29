"""Exercise the real message route with synthetic camera bytes and known landmarks."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import cv2
import numpy as np
from starlette.applications import Starlette
from starlette.routing import WebSocketRoute
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from tracking import Tracker, decode_frame
from transport import Connection, play
from config import HERO_RADIUS, HISTORY_SIZE, NET_Y
from game import Hero
from session import Session


def jpeg() -> bytes:
    frame = np.full((32, 40, 3), [15, 40, 220], np.uint8)
    success, encoded = cv2.imencode(".jpg", frame)
    assert success
    return encoded.tobytes()


class TransportTests(unittest.TestCase):
    def test_audio_only_on_new_catches_and_the_final_miss(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch("transport.Tracker") as factory:
            detector = factory.return_value
            detector.method = "hand"
            detector.position.return_value = 0.5
            session = Session(Path(directory))
            connection = Connection(session)
            frame = {"bytes": jpeg()}
            def command(action: str, now: float) -> dict:
                return connection.handle({"text": json.dumps({"action": action})}, now)
            try:
                self.assertNotIn("sound", command("new", 0))
                for i in range(HISTORY_SIZE + 1):
                    self.assertNotIn("sound", connection.handle(frame, i * 0.05))
                game = session.game
                y = NET_Y - HERO_RADIUS - 1
                game.heroes = [Hero(game.net, y, 0), Hero(game.net, y, 1)]
                self.assertEqual(connection.handle(frame, 0.3)["sound"],
                                 {"id": 1, "captures": 2, "defeat": False})
                self.assertNotIn("sound", command("pause", 0.31))
                self.assertNotIn("sound", command("resume", 3))
                self.assertNotIn("sound", connection.handle(frame, 3.1))
                game.heroes = [Hero(0, y, 2) for _ in range(3)]
                self.assertEqual(connection.handle(frame, 3.2)["sound"],
                                 {"id": 2, "captures": 0, "defeat": True})
                self.assertNotIn("sound", connection.handle(frame, 3.3))
                command("new", 4)
                for i in range(HISTORY_SIZE):
                    connection.handle(frame, 4 + i * 0.05)
                self.assertNotIn("sound", command("end", 6))
            finally:
                connection.close()

    def test_new_game_starts_from_camera_frames_without_other_actions(self) -> None:
        from app import create_app

        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            self.assertEqual(client.get("/").status_code, 200)
            for name in ("capture", "game-over"):
                clip = client.get(f"/assets/audio/{name}.wav")
                self.assertEqual(clip.status_code, 200)
                self.assertEqual(clip.content[:4], b"RIFF")
            with client.websocket_connect("ws://127.0.0.1/play", headers={"origin": "http://127.0.0.1"}) as tab:
                self.assertIn("new", tab.receive_json()["actions"])
                tab.send_json({"action": "new"})
                self.assertEqual(tab.receive_json()["phase"], "calibration")
                frame = jpeg()
                with patch("transport.Tracker") as factory:
                    detector = factory.return_value
                    detector.method = "hand"
                    detector.position.return_value = None
                    tab.send_bytes(frame)
                    self.assertEqual(tab.receive_json()["phase"], "calibration")
                    detector.position.return_value = 0.42
                    for _ in range(HISTORY_SIZE - 1):
                        tab.send_bytes(frame)
                        self.assertEqual(tab.receive_json()["phase"], "calibration")
                    tab.send_bytes(frame)
                    state = tab.receive_json()
                    self.assertEqual((state["phase"], state["score"], state["lives"]), ("playing", 0, 3))

    def test_decode_colour_and_bad_input(self) -> None:
        rgb = decode_frame(jpeg())
        self.assertEqual(rgb.shape, (32, 40, 3))
        self.assertGreater(rgb[0, 0, 0], rgb[0, 0, 2])
        for payload in (b"", b"bad", b"\xff\xd8"):
            with self.assertRaises(ValueError):
                decode_frame(payload)

    def test_full_size_portrait_and_landscape_keep_all_four_edges(self) -> None:
        for height, width in ((360, 640), (640, 360)):
            with self.subTest(height=height, width=width):
                frame = np.zeros((height, width, 3), np.uint8)
                frame[:12, :] = 48
                frame[-12:, :] = 96
                frame[:, :12] = 144
                frame[:, -12:] = 192
                ok, encoded = cv2.imencode(".jpg", frame)
                self.assertTrue(ok)
                rgb = decode_frame(encoded.tobytes())
                self.assertEqual(rgb.shape, frame.shape)
                for y, x in ((0, width // 2), (-1, width // 2),
                             (height // 2, 0), (height // 2, -1)):
                    self.assertAlmostEqual(int(rgb[y, x, 0]), int(frame[y, x, 0]), delta=2)

    def test_landmark_selection_mirror_ambiguity_and_timestamps(self) -> None:
        rgb = decode_frame(jpeg())
        for mode in ("hand", "head"):
            tracker = Tracker.__new__(Tracker)
            tracker.method, tracker.last_ms, tracker.detector = mode, -1, Mock()
            points = [SimpleNamespace(x=0.6) for _ in range(21)]
            for i in ((0, 5, 9, 13, 17) if mode == "hand" else (2,)):
                points[i].x = 0.2
            groups = [points] if mode == "hand" else [SimpleNamespace(keypoints=points)]
            result = SimpleNamespace(hand_landmarks=groups, detections=groups)
            tracker.detector.detect_for_video.return_value = result
            self.assertAlmostEqual(tracker.position(rgb, 1), 0.8)
            groups.extend(groups)
            self.assertIsNone(tracker.position(rgb, 1))
            self.assertEqual(tracker.last_ms, 1001)
            groups.clear()
            self.assertIsNone(tracker.position(rgb, 2))

    def test_socket_isolation_errors_and_detector_cleanup(self) -> None:
        app = Starlette(routes=[WebSocketRoute("/play", play)])
        with TestClient(app, base_url="http://127.0.0.1") as client:
            url = "ws://127.0.0.1/play"
            with self.assertRaises(WebSocketDisconnect):
                with client.websocket_connect(url, headers={"origin": "http://elsewhere"}):
                    pass
            headers = {"origin": "http://127.0.0.1"}
            with patch("transport.Tracker") as factory:
                detector = factory.return_value
                detector.method = "hand"
                detector.position.return_value = 0.3
                with client.websocket_connect(url, headers=headers) as one, client.websocket_connect(url, headers=headers) as two:
                    self.assertEqual(one.receive_json()["phase"], "idle")
                    self.assertEqual(two.receive_json()["phase"], "idle")
                    one.send_json({"action": "new"})
                    self.assertEqual(one.receive_json()["phase"], "calibration")
                    one.send_bytes(b"broken")
                    self.assertTrue(one.receive_json()["frameReply"])
                    one.send_bytes(jpeg())
                    self.assertEqual(one.receive_json()["phase"], "calibration")
                    two.send_text(json.dumps({"action": "pause"}))
                    self.assertEqual(two.receive_json()["phase"], "idle")
                detector.close.assert_called_once()
