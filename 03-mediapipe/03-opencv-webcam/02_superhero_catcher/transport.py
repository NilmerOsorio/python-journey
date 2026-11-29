"""A serial message loop per tab keeps camera bytes outside Gradio's file cache."""
import asyncio
import json
import tempfile
from pathlib import Path
from time import monotonic
from typing import Any

from starlette.websockets import WebSocket, WebSocketDisconnect

from session import Session
from tracking import Tracker, decode_frame
from deployment import Settings


class Connection:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.tracker: Tracker | None = None
        self.sound_sequence = 0

    def close(self) -> None:
        if self.tracker is not None:
            self.tracker.close()
            self.tracker = None

    def frame(self, payload: bytes, now: float) -> None:
        if self.session.phase not in ("playing", "calibration"):
            return
        rgb = decode_frame(payload)
        try:
            if self.tracker is None:
                self.tracker = Tracker(self.session.method)
            self.session.observe(self.tracker.position(rgb, now), now)
        except (OSError, RuntimeError, ValueError) as error:
            self.close()
            self.session.missing()
            self.session.phase = "paused" if self.session.active else "idle"
            retry = "Resume" if self.session.active else "New Game"
            self.session.message = f"Tracker unavailable. {error} Press {retry} to retry."

    def handle(self, message: dict[str, Any], now: float) -> dict[str, Any]:
        frame_reply = False
        export = False
        feedback = ""
        previous_game = self.session.game
        previous_catches = previous_game.catches if previous_game else 0
        had_lives = bool(previous_game and previous_game.lives)
        try:
            payload = message.get("bytes")
            if payload is not None:
                frame_reply = True
                self.frame(payload, now)
            else:
                data = json.loads(message["text"])
                action = data["action"]
                frame_reply = action == "no_frame"
                if frame_reply:
                    action = "absent"
                self.session.command(action, data.get("value"), now)
                export = action == "export"
                if self.tracker and self.tracker.method != self.session.method:
                    self.close()
        except (ValueError, KeyError, TypeError) as error:
            if frame_reply:
                self.session.missing()
            feedback = str(error)
        if self.session.phase not in ("playing", "calibration"):
            self.close()
        state = self.session.snapshot(export)
        if previous_game is not None and previous_game is self.session.game:
            captures = previous_game.catches - previous_catches
            defeat = had_lives and not previous_game.lives
            if captures or defeat:
                self.sound_sequence += 1
                state["sound"] = {"id": self.sound_sequence, "captures": captures, "defeat": defeat}
        state.update(frameReply=frame_reply, feedback=feedback)
        return state


async def play(socket: WebSocket) -> None:
    """Release the detector on disconnect, including an unexpected browser closure."""
    host = socket.headers.get("host", "")
    origin = socket.headers.get("origin")
    settings = getattr(socket.app.state, "settings", None) or Settings.from_environment()
    if not settings.accepts(host, origin):
        await socket.close(code=1008)
        return
    count = getattr(socket.app.state, "connections", 0)
    if count >= settings.max_connections:
        await socket.close(code=1013)
        return
    socket.app.state.connections = count + 1
    temporary = None
    connection = None
    try:
        await socket.accept()
        # Numerical files for public players are erased when their socket disconnects.
        temporary = tempfile.TemporaryDirectory(prefix="superhero-results-") if settings.public_origin else None
        connection = Connection(Session(Path(temporary.name))) if temporary else Connection(Session())
        await socket.send_json(connection.session.snapshot())
        while True:
            try:
                message = await asyncio.wait_for(socket.receive(), timeout=settings.tracker_idle_seconds)
            except asyncio.TimeoutError:
                connection.close()
                connection.session.missing()
                continue
            if message["type"] == "websocket.disconnect":
                break
            state = await asyncio.to_thread(connection.handle, message, monotonic())
            await socket.send_json(state)
    except WebSocketDisconnect:
        pass
    finally:
        if connection:
            connection.close()
        socket.app.state.connections -= 1
        if temporary:
            temporary.cleanup()
