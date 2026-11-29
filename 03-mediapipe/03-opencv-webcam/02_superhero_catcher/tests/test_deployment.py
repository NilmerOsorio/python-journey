"""Check the public origin boundary, session limits and numerical file cleanup."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import create_app
from deployment import Settings


class PublicDeploymentTests(unittest.TestCase):
    def test_public_origin_and_local_origin_are_exact(self) -> None:
        settings = Settings(public_origin="https://hero.onrender.com", max_connections=1)
        self.assertTrue(settings.accepts("hero.onrender.com", "https://hero.onrender.com"))
        self.assertFalse(settings.accepts("hero.onrender.com", "http://hero.onrender.com"))
        self.assertFalse(settings.accepts("evil.onrender.com", "https://hero.onrender.com"))
        self.assertFalse(settings.accepts("hero.onrender.com", None))
        self.assertTrue(settings.accepts("127.0.0.1:7860", "http://127.0.0.1:7860"))

    def test_public_sessions_are_isolated_limited_and_erased(self) -> None:
        settings = Settings(public_origin="https://hero.onrender.com", max_connections=2)
        app = create_app(settings)
        temporary_directories = []
        import transport
        original = transport.tempfile.TemporaryDirectory

        def tracked(*args, **kwargs):
            folder = original(*args, **kwargs)
            temporary_directories.append(Path(folder.name))
            return folder

        with patch("transport.tempfile.TemporaryDirectory", side_effect=tracked):
            with TestClient(app, base_url="https://hero.onrender.com") as client:
                self.assertEqual(client.get("/healthz").json(), {"status": "ok"})
                self.assertEqual(client.get("/assets/audio/capture.wav").status_code, 200)
                self.assertEqual(client.get("/gradio_api/file=/etc/passwd").status_code, 403)
                with self.assertRaises(WebSocketDisconnect):
                    with client.websocket_connect("wss://hero.onrender.com/play", headers={"origin": "https://other.onrender.com"}):
                        pass
                with client.websocket_connect("wss://hero.onrender.com/play", headers={"origin": settings.public_origin}) as first:
                    with client.websocket_connect("wss://hero.onrender.com/play", headers={"origin": settings.public_origin}) as second:
                        self.assertEqual(first.receive_json()["phase"], "idle")
                        self.assertEqual(second.receive_json()["phase"], "idle")
                        self.assertEqual(app.state.connections, 2)
                        with self.assertRaises(WebSocketDisconnect):
                            with client.websocket_connect("wss://hero.onrender.com/play", headers={"origin": settings.public_origin}):
                                pass
                        first.send_text(json.dumps({"action": "new"}))
                        self.assertEqual(first.receive_json()["phase"], "calibration")
                        second.send_text(json.dumps({"action": "export"}))
                        self.assertEqual(second.receive_json()["phase"], "idle")
                self.assertEqual(app.state.connections, 0)
        self.assertTrue(temporary_directories)
        self.assertTrue(all(not directory.exists() for directory in temporary_directories))


if __name__ == "__main__":
    unittest.main()
