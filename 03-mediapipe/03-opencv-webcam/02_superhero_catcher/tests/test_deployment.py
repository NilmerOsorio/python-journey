"""Check the public origin boundary, session limits and numerical file cleanup."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import create_app, main
from deployment import Settings
from sharing import public_link
from gradio import networking, tunneling
from types import SimpleNamespace
from unittest.mock import Mock


class PublicDeploymentTests(unittest.TestCase):
    def test_sharing_access_denied_reports_the_helper_and_security_history(self) -> None:
        with patch.object(sys, "argv", ["app.py", "--share"]), \
                patch("app.socket.create_server"), \
                patch("app.Settings.from_environment", return_value=Settings()), \
                patch("sharing.public_link", side_effect=PermissionError("Access denied")):
            with self.assertRaises(SystemExit) as stopped:
                main()
        message = str(stopped.exception)
        self.assertIn("Windows denied access", message)
        self.assertIn("Protection history", message)
        self.assertIn("sharing", message)

    def test_gradio_tunnel_origin_accepts_forwarded_local_host(self) -> None:
        settings = Settings(public_origin="https://heroes.gradio.live")
        self.assertTrue(settings.accepts("127.0.0.1:7860", settings.public_origin))
        self.assertFalse(settings.accepts("127.0.0.1:7860", "https://other.gradio.live"))
        with TestClient(create_app(settings), base_url="https://heroes.gradio.live") as client:
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(client.get("/assets/audio/capture.wav").content[:4], b"RIFF")
            self.assertEqual(client.get("/healthz", headers={"host": "other.gradio.live"}).status_code, 400)
            with client.websocket_connect("/play", headers={"origin": settings.public_origin,
                                                           "host": "127.0.0.1:7860"}) as tab:
                self.assertEqual(tab.receive_json()["phase"], "idle")
                tab.send_json({"action": "new"})
                self.assertEqual(tab.receive_json()["phase"], "calibration")

    def test_tunnel_cleanup_after_startup_failure_and_normal_exit(self) -> None:
        previous = (tunneling.BINARY_FOLDER, tunneling.BINARY_PATH, networking.CERTIFICATE_PATH)
        for failure in (False, True):
            with self.subTest(failure=failure):
                process = Mock()
                tunnel = SimpleNamespace(proc=process, kill=Mock())
                unrelated = SimpleNamespace(proc=None, kill=Mock())

                def connect(**kwargs):
                    self.assertEqual((kwargs["local_host"], kwargs["local_port"]), ("127.0.0.1", 7860))
                    tunneling.CURRENT_TUNNELS.append(tunnel)
                    if failure:
                        raise RuntimeError("Connection failed")
                    return "http://heroes.gradio.live"

                with patch.object(tunneling, "CURRENT_TUNNELS", [unrelated]), \
                        patch.object(networking, "setup_tunnel", side_effect=connect):
                    if failure:
                        with self.assertRaises(RuntimeError):
                            with public_link(7860):
                                self.fail("A failed tunnel must not start the game server.")
                    else:
                        with public_link(7860) as origin:
                            self.assertEqual(origin, "https://heroes.gradio.live")
                    tunnel.kill.assert_called_once()
                    process.wait.assert_called_once_with(timeout=5)
                    unrelated.kill.assert_not_called()
                    self.assertEqual(tunneling.CURRENT_TUNNELS, [unrelated])
                self.assertEqual((tunneling.BINARY_FOLDER, tunneling.BINARY_PATH,
                                  networking.CERTIFICATE_PATH), previous)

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
