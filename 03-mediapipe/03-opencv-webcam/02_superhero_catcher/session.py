"""Coordinate one player and hold the net through brief hand-tracking dropouts."""
import json
import math
from pathlib import Path
from typing import Any

from config import (CATCHES_PER_EXTRA_LIFE, HAND_LOSS_GRACE, HEIGHT, HERO_RADIUS, MAX_FRAME_GAP,
                    NET_HALF_WIDTH, NET_Y, ROOT, STARTING_LIVES, WIDTH)
from controller import Controller
from game import Game
from metrics import Results


class Session:
    def __init__(self, directory: Path = ROOT / "results") -> None:
        self.results = Results(directory)
        self.controller = Controller()
        self.method = self.start_method = "hand"
        self.phase = "idle"
        self.game: Game | None = None
        self.active = False
        self.changes = self.losses = 0
        self.last: float | None = None
        self.last_seen: float | None = None
        self.held_position = 0.5
        self.message = "Select New game to play."
        self.save_error = ""

    def reset_clock(self) -> None:
        self.controller.recent.clear()
        self.last = None
        self.last_seen = None

    def missing(self) -> None:
        if self.phase == "playing" and self.last is not None:
            self.losses += 1
        self.reset_clock()
        if self.phase == "calibration":
            self.message = self.camera_prompt()
        elif self.phase == "playing":
            self.message = "Tracking paused. Keep one " + ("hand" if self.method == "hand" else "face") + " in view."

    def camera_prompt(self) -> str:
        return "Show one hand to the camera." if self.method == "hand" else "Look towards the camera."

    def begin_calibration(self) -> None:
        self.reset_clock()
        self.controller = Controller(self.method)
        self.phase = "calibration"
        self.message = self.camera_prompt()

    def advance_game(self, elapsed: float, position: float) -> None:
        """Apply the same game rules to a tracked or briefly held net."""
        if self.game is not None:
            self.game.advance(elapsed, position)
            if not self.game.lives:
                self.finish("game_over")

    def observe(self, position: float | None, now: float) -> None:
        if self.phase not in ("playing", "calibration"):
            return
        if position is not None and not math.isfinite(position):
            self.missing()
            return
        if self.last is not None and now - self.last > MAX_FRAME_GAP:
            self.missing()
        # Only fresh hand-camera frames can bridge a dropout. The simulation clock
        # may advance during the hold, but its deadline uses the last real detection.
        if (self.phase == "playing" and self.method == "hand" and self.last is not None
                and self.last_seen is not None and (position is None or self.last > self.last_seen)):
            deadline = self.last_seen + HAND_LOSS_GRACE
            end = min(now, deadline)
            self.advance_game(max(0.0, end - self.last), self.held_position)
            if self.phase != "playing":
                return
            self.last = end
            if now >= deadline:
                self.missing()
            elif position is None:
                return
        if position is None:
            self.missing()
            return
        dt = 0.0 if self.last is None else max(0.0, now - self.last)
        self.last = now
        self.last_seen = now
        mapped = self.controller.position(position)
        if self.phase == "calibration":
            if mapped is None:
                self.message = "Hold there for a moment."
            elif self.active:
                self.phase = "paused"
                self.message = "Ready. Press Resume to continue your game."
                self.reset_clock()
            else:
                self.start_game()
        elif self.game is not None and mapped is not None:
            self.message = "Move horizontally to catch the falling heroes."
            self.held_position = mapped
            self.advance_game(dt, mapped)

    def finish(self, reason: str) -> None:
        if not self.active or self.game is None:
            return
        self.results.record(self.game, self.start_method, self.method, self.changes,
                            self.losses, reason)
        self.active = False
        self.phase = "finished"
        self.reset_clock()
        self.message = "Game over." if reason == "game_over" else "Game ended."
        try:
            self.results.save()
            self.save_error = ""
        except OSError:
            self.save_error = "Could not save to results/. Download this tab's JSON before closing."

    def actions(self) -> list[str]:
        allowed = []
        if self.phase != "calibration":
            allowed.append("new")
        if self.phase in ("calibration", "playing", "paused"):
            allowed.append("pause")
        if self.phase in ("camera_off", "paused"):
            allowed.append("resume")
        if self.active or self.phase in ("calibration", "camera_off"):
            allowed.append("end")
        if len(self.results.table):
            allowed.append("export")
        return allowed

    def command(self, action: str, value: Any, now: float) -> None:
        if action == "method":
            if value not in ("hand", "head") or value == self.method:
                return
            self.method = value
            self.changes += int(self.active)
            if self.phase == "camera_off":
                self.controller = Controller(self.method)
            elif self.active or self.phase == "calibration":
                self.begin_calibration()
            return
        if action == "absent":
            self.missing()
        elif action not in self.actions():
            return
        elif action == "new":
            if self.active:
                self.finish("restart")
            self.game = None
            self.begin_calibration()
        elif action == "pause":
            self.phase = "camera_off"
            self.message = "Camera stopped. Select Resume to continue."
            self.reset_clock()
        elif action == "resume":
            if self.controller.centre is None:
                self.begin_calibration()
            else:
                self.phase = "playing"
                self.message = "Waiting for tracking."
                self.reset_clock()
        elif action == "end":
            if self.active:
                self.finish("end")
            else:
                self.phase = "idle"
                self.reset_clock()
                self.message = "Select New Game to play."

    def start_game(self) -> None:
        """Start the simulation after a short run of valid camera observations."""
        self.game = Game()
        self.active = True
        self.changes = self.losses = 0
        self.start_method = self.method
        self.phase = "playing"
        self.message = "Game started. Waiting for tracking."
        self.reset_clock()

    def snapshot(self, export: bool = False) -> dict[str, Any]:
        game = self.game
        state = {
            "message": " ".join(filter(None, (self.message, self.save_error))),
            "phase": self.phase, "method": self.method, "actions": self.actions(),
            "score": game.score if game else 0,
            "streak": game.streak if game else 0, "streakGoal": CATCHES_PER_EXTRA_LIFE,
            "extraLivesEarned": game.extra_lives_earned if game else 0,
            "level": game.level if game else 1, "lives": len(game.lives) if game else STARTING_LIVES,
            "net": game.net if game else WIDTH / 2, "netY": NET_Y, "netHalf": NET_HALF_WIDTH,
            "radius": HERO_RADIUS, "width": WIDTH, "height": HEIGHT,
            "heroes": [(h.x, h.y, h.costume) for h in game.heroes] if game else [],
        }
        if len(self.results.table):
            row = self.results.table.iloc[-1]
            state["resultsText"] = (f"{len(self.results.table)} game(s). Last game: "
                                    f"{int(row.score)} points, {int(row.catches)} caught, "
                                    f"{int(row.misses)} missed in {row.active_seconds:.1f} active seconds.")
            if export:
                state["download"] = json.loads(self.results.table.to_json(orient="records"))
        return state
