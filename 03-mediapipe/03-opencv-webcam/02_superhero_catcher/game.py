"""Camera-independent simulation. Distances are logical pixels, time is seconds."""
from dataclasses import dataclass, field
from random import Random

from config import (BASE_SPEED, CATCHES_PER_EXTRA_LIFE, CATCHES_PER_LEVEL, HERO_RADIUS,
                    NET_HALF_WIDTH, NET_Y, POINTS_PER_CATCH, SPAWN_INTERVAL,
                    STARTING_LIVES, WIDTH)


@dataclass
class Hero:
    x: float
    y: float
    costume: int


@dataclass
class Game:
    heroes: list[Hero] = field(default_factory=list)
    lives: list[int] = field(default_factory=lambda: list(range(1, STARTING_LIVES + 1)))
    catches: int = 0
    misses: int = 0
    seconds: float = 0.0
    until_spawn: float = 0.0
    net: float = WIDTH / 2
    rng: Random = field(default_factory=Random, repr=False)
    streak: int = 0
    extra_lives_earned: int = 0

    @property
    def score(self) -> int:
        return self.catches * POINTS_PER_CATCH

    @property
    def level(self) -> int:
        return 1 + self.catches // CATCHES_PER_LEVEL

    @property
    def speed(self) -> float:
        """Return the cumulative multiplier for the one-based level."""
        return 1.5 ** (self.level - 1)

    def advance(self, elapsed: float, position: float) -> None:
        """Test the hero's leading edge when it crosses the mouth of the moving net."""
        if not self.lives or elapsed < 0:
            return
        destination = NET_HALF_WIDTH + position * (WIDTH - 2 * NET_HALF_WIDTH)
        if elapsed == 0:
            self.net = destination
            return

        # A catch can change the speed partway through this update. Move up to
        # the next crossing or spawn, resolve it, then use the current level again.
        start_net = self.net
        remaining = elapsed
        while self.lives:
            velocity = BASE_SPEED * self.speed
            first = max(self.heroes, key=lambda hero: hero.y, default=None)
            time_to_rim = float("inf")
            if first is not None:
                time_to_rim = max(0.0, (NET_Y - HERO_RADIUS - first.y) / velocity)
            step = min(remaining, self.until_spawn, time_to_rim)
            for hero in self.heroes:
                hero.y += velocity * step
            remaining -= step
            self.until_spawn -= step
            self.seconds += step
            self.net = start_net + (destination - start_net) * ((elapsed - remaining) / elapsed)

            if first is not None and step == time_to_rim:
                self.heroes.remove(first)
                if abs(first.x - self.net) <= NET_HALF_WIDTH + HERO_RADIUS:
                    self.catches += 1
                    self.streak += 1
                    if self.streak == CATCHES_PER_EXTRA_LIFE:
                        self.lives.append(len(self.lives) + 1)
                        self.extra_lives_earned += 1
                        self.streak = 0
                else:
                    self.streak = 0
                    self.misses += 1
                    self.lives.pop()
                    if not self.lives:
                        self.heroes.clear()
                continue
            if self.until_spawn == 0:
                self.heroes.append(Hero(
                    self.rng.uniform(HERO_RADIUS, WIDTH - HERO_RADIUS),
                    -HERO_RADIUS, self.rng.randrange(3),
                ))
                self.until_spawn = SPAWN_INTERVAL
                continue
            break
