"""Learn the player's neutral position and adapt each side as they move."""
from collections import deque
from dataclasses import dataclass, field
from statistics import mean, median

from config import HISTORY_SIZE, INITIAL_HALF_RANGE


@dataclass
class Controller:
    method: str = "hand"
    recent: deque[float] = field(default_factory=lambda: deque(maxlen=HISTORY_SIZE))
    centre: float | None = None
    left: float = 0.0
    right: float = 1.0

    def position(self, raw: float) -> float | None:
        self.recent.append(min(1.0, max(0.0, raw)))
        if self.centre is None:
            if len(self.recent) < HISTORY_SIZE:
                return None
            self.centre = median(self.recent)
            reach = INITIAL_HALF_RANGE[self.method]
            self.left = max(0.0, self.centre - reach)
            self.right = min(1.0, self.centre + reach)
            return 0.5

        # Only sustained movement widens the range. One outlier cannot move an edge.
        if len(self.recent) == HISTORY_SIZE:
            self.left = min(self.left, max(self.recent))
            self.right = max(self.right, min(self.recent))
        x = mean(self.recent)
        if x < self.centre:
            return 0.5 * max(0.0, (x - self.left) / (self.centre - self.left))
        if x > self.centre:
            return 0.5 + 0.5 * min(1.0, (x - self.centre) / (self.right - self.centre))
        return 0.5
