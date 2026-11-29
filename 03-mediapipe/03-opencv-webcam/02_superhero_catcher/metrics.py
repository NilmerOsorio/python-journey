"""One numerical DataFrame and one atomically replaced JSON file per session."""
import os
from pathlib import Path
from uuid import uuid4

import pandas as pd

from config import user_directory
from game import Game

COLUMNS = ("game", "start_mode", "end_mode", "mode_changes", "score", "level",
           "catches", "misses", "remaining_lives", "active_seconds", "catch_rate",
           "final_speed", "tracking_losses", "end_reason")
MODE_CODES = {"hand": 1, "head": 2}
END_CODES = {"game_over": 1, "end": 2, "restart": 3}


class Results:
    def __init__(self, directory: Path | None = None) -> None:
        if directory is None:
            directory = user_directory() / "results"
        self.table = pd.DataFrame(columns=COLUMNS)
        self.path = directory / f"session-{uuid4().hex}.json"

    def record(self, game: Game, start: str, end: str, changes: int,
               losses: int, reason: str) -> None:
        resolved = game.catches + game.misses
        row = (len(self.table) + 1, MODE_CODES[start], MODE_CODES[end], changes,
               game.score, game.level, game.catches, game.misses, len(game.lives),
               round(game.seconds, 6), round(game.catches / resolved, 6) if resolved else 0.0,
               game.speed, losses, END_CODES[reason])
        self.table = pd.DataFrame.from_records(
            [*self.table.itertuples(index=False, name=None), row], columns=COLUMNS
        )

    def save(self) -> None:
        self.path.parent.mkdir(exist_ok=True, parents=True)
        temporary = self.path.with_suffix(".tmp")
        try:
            self.table.to_json(temporary, orient="records", indent=2)
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)
