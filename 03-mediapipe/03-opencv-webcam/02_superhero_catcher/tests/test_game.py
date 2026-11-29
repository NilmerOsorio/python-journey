"""Deterministic checks. Run from the activity with python -m unittest discover -s tests."""
import json
import tempfile
import unittest
from pathlib import Path

from pandas.api.types import is_numeric_dtype

from config import (BASE_SPEED, CATCHES_PER_LEVEL, HAND_LOSS_GRACE, HERO_RADIUS, HISTORY_SIZE, MAX_FRAME_GAP,
                    NET_HALF_WIDTH, NET_Y, WIDTH)
from controller import Controller
from game import Game, Hero
from session import Session

CROSSING_Y = NET_Y - HERO_RADIUS - 1


def show_player(session: Session, start: float = 0.0) -> None:
    for i in range(HISTORY_SIZE):
        session.observe(0.5, start + i * 0.04)


class GameTests(unittest.TestCase):
    def test_catches_resolve_once_at_level_boundaries(self) -> None:
        game = Game(until_spawn=100)
        for count in range(1, 22):
            game.heroes.append(Hero(WIDTH / 2, CROSSING_Y, 0))
            game.advance(0.1, 0.5)
            game.advance(0.1, 0.5)
            self.assertFalse(game.heroes)
            self.assertEqual((game.score, game.level), (count * 10, 1 + count // 10))
        self.assertEqual((len(game.lives), game.streak, game.extra_lives_earned), (4, 1, 1))

    def test_broken_streak_repeat_rewards_and_spending_earned_lives(self) -> None:
        game = Game(until_spawn=100)

        def resolve(count: int, caught: bool) -> None:
            x = WIDTH / 2 if caught else 0
            game.heroes.extend(Hero(x, CROSSING_Y, 0) for _ in range(count))
            game.advance(0.1, 0.5)

        resolve(10, True)
        resolve(1, False)
        self.assertEqual((game.streak, len(game.lives)), (0, 2))
        resolve(15, True)
        self.assertEqual((game.streak, len(game.lives)), (15, 2))
        resolve(5, True)
        self.assertEqual((game.streak, len(game.lives)), (0, 3))
        resolve(20, True)
        self.assertEqual((game.streak, len(game.lives), game.extra_lives_earned), (0, 4, 2))
        self.assertEqual((game.score, game.level, game.speed), (500, 6, 1.5 ** 5))
        resolve(3, False)
        self.assertEqual(len(game.lives), 1)
        resolve(1, True)
        self.assertEqual((game.score, game.streak), (510, 1))
        resolve(1, False)
        self.assertEqual((game.lives, game.streak), ([], 0))

    def test_three_misses_stop_all_further_scoring(self) -> None:
        game = Game(heroes=[Hero(5, CROSSING_Y, 0) for _ in range(6)])
        game.advance(0.1, 0.5)
        game.advance(5, 0)
        self.assertEqual((game.lives, game.misses, game.score), ([], 3, 0))

    def test_crossing_uses_interpolated_net_position(self) -> None:
        game = Game(net=NET_HALF_WIDTH, until_spawn=100)
        game.heroes.append(Hero(WIDTH / 2, NET_Y - HERO_RADIUS - BASE_SPEED * 0.25, 0))
        game.advance(0.5, 1)
        self.assertEqual(game.catches, 1)

    def test_variable_frame_rates_and_speed(self) -> None:
        for catches, velocity in ((0, 120), (10, 180), (20, 270), (30, 405)):
            a, b = Game(catches=catches), Game(catches=catches)
            a.rng.seed(7)
            b.rng.seed(7)
            for dt in (0.12, 0.08, 0.10):
                a.advance(dt, 0.5)
            for _ in range(3):
                b.advance(0.1, 0.5)
            self.assertEqual(len(a.heroes), 1)
            for hero, other in zip(a.heroes, b.heroes, strict=True):
                self.assertAlmostEqual(hero.y, other.y)
            self.assertAlmostEqual(a.heroes[0].y + HERO_RADIUS, 0.3 * velocity)

    def test_level_change_applies_to_survivors_and_new_spawns_within_tick(self) -> None:
        def scenario() -> Game:
            game = Game(catches=9, until_spawn=0.375)
            game.rng.seed(4)
            game.heroes = [Hero(WIDTH / 2, NET_Y - HERO_RADIUS - 30, 0), Hero(80, 20, 1)]
            return game

        single, split = scenario(), scenario()
        single.advance(0.5, 0.5)
        for _ in range(4):
            split.advance(0.125, 0.5)
        self.assertEqual(single.level, 2)
        self.assertEqual(single.heroes, split.heroes)
        survivor, newcomer = single.heroes
        # Catch at 0.25 s: the survivor travels 30 px before it and 45 px after.
        self.assertEqual(survivor.y, 95)
        self.assertEqual(newcomer.y, -HERO_RADIUS + 22.5)

    def test_fast_spawn_can_reach_net_in_its_birth_tick(self) -> None:
        game = Game(catches=50)
        game.rng.seed(7)
        game.advance(0.5, 0.5)
        self.assertFalse(game.heroes)
        self.assertEqual(game.catches - 50 + game.misses, 1)

    def test_speed_rises_only_at_each_level_boundary(self) -> None:
        game = Game()
        previous_speed = game.speed
        self.assertEqual(previous_speed, 1)
        for catches in range(1, 201):
            game.catches = catches
            if catches % CATCHES_PER_LEVEL == 0:
                self.assertEqual(game.speed, 1.5 * previous_speed)
            else:
                self.assertEqual(game.speed, previous_speed)
            previous_speed = game.speed

    def test_automatic_centre_and_adaptive_edges(self) -> None:
        for method in ("hand", "head"):
            control = Controller(method)
            for x in [0.4, 0.41, 0.9, 0.39]:
                self.assertIsNone(control.position(x))
            self.assertEqual(control.position(0.4), 0.5)
            original_left = control.left
            control.position(0)
            self.assertEqual(control.left, original_left)
            for raw, want in ((0.05, 0), (0.4, 0.5), (0.95, 1)):
                for _ in range(HISTORY_SIZE):
                    result = control.position(raw)
                self.assertAlmostEqual(result, want)
            self.assertEqual((control.left, control.right), (0.05, 0.95))
            self.assertEqual(len(control.recent), HISTORY_SIZE)


class SessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.session = Session(self.directory)
        self.session.command("new", None, 0)
        show_player(self.session)

    def test_unbroken_streaks_accumulate_lives_above_starting_allowance(self) -> None:
        s = self.session
        s.game.until_spawn = 100
        s.observe(0.5, 1)
        for catches in range(1, 41):
            s.game.heroes.append(Hero(WIDTH / 2, CROSSING_Y, 0))
            s.observe(0.5, 1 + catches * 0.1)
            state = s.snapshot()
            self.assertEqual(state["lives"], 3 + catches // 20)
            self.assertEqual(state["extraLivesEarned"], catches // 20)
            self.assertEqual(state["streak"], catches % 20)
        self.assertEqual(s.game.misses, 0)

    def test_reward_feedback_survives_same_frame_miss_and_resets_on_restart(self) -> None:
        s = self.session
        s.observe(0.5, 1)
        s.game.heroes = [Hero(WIDTH / 2, CROSSING_Y, 0) for _ in range(19)]
        s.observe(0.5, 1.1)
        self.assertEqual(s.snapshot()["streak"], 19)
        s.command("pause", None, 2)
        s.command("resume", None, 3)
        s.observe(0.5, 3)
        s.game.heroes = [Hero(WIDTH / 2, CROSSING_Y, 0), Hero(0, CROSSING_Y - 1, 0)]
        s.observe(0.5, 3.1)
        state = s.snapshot()
        self.assertEqual((state["lives"], state["extraLivesEarned"], state["streak"]), (3, 1, 0))
        self.assertEqual((state["score"], state["level"], state["streakGoal"]), (200, 3, 20))
        s.game.heroes = [Hero(WIDTH / 2, CROSSING_Y, 0)]
        s.observe(0.5, 3.2)
        self.assertEqual(s.snapshot()["streak"], 1)
        s.command("new", None, 4)
        show_player(s, 4)
        state = s.snapshot()
        self.assertEqual((state["lives"], state["extraLivesEarned"], state["streak"]), (3, 0, 0))

    def test_tracking_loss_and_recovery_clear_history(self) -> None:
        s = self.session
        s.observe(0.25, 1)
        s.observe(0.25, 1.1)
        s.observe(None, 1.2)
        s.observe(None, 1.5)
        self.assertFalse(s.controller.recent)
        s.observe(0.75, 10)
        self.assertAlmostEqual(s.game.seconds, 0.1 + HAND_LOSS_GRACE)
        self.assertEqual(s.losses, 1)
        self.assertEqual(s.game.net, WIDTH - NET_HALF_WIDTH)
        s.observe(0.25, 10 + MAX_FRAME_GAP + 1)
        self.assertEqual(s.losses, 2)
        self.assertEqual(s.game.net, NET_HALF_WIDTH)
        self.assertAlmostEqual(s.game.seconds, 0.1 + HAND_LOSS_GRACE)

    def test_brief_hand_dropout_holds_net_and_keeps_scoring(self) -> None:
        s = self.session
        s.observe(0.5, 1)
        s.game.heroes = [Hero(s.game.net, CROSSING_Y, 0)]
        s.observe(None, 1.08)
        self.assertEqual((s.game.score, s.game.net, s.losses), (10, WIDTH / 2, 0))
        s.observe(0.6, 1.16)
        self.assertAlmostEqual(s.game.seconds, 0.16)
        self.assertGreater(s.game.net, WIDTH / 2)
        self.assertEqual(s.losses, 0)

    def test_late_return_caps_hold_and_absent_freezes_immediately(self) -> None:
        s = self.session
        s.observe(0.5, 1)
        s.observe(None, 1.1)
        s.observe(0.75, 1.5)
        self.assertAlmostEqual(s.game.seconds, HAND_LOSS_GRACE)
        self.assertEqual(s.losses, 1)
        s.command("absent", None, 1.51)
        s.observe(None, 1.6)
        s.observe(0.5, 2)
        self.assertAlmostEqual(s.game.seconds, HAND_LOSS_GRACE)
        self.assertEqual(s.losses, 2)

    def test_defeat_during_hand_hold_ends_and_records_once(self) -> None:
        s = self.session
        s.observe(0.5, 1)
        s.game.heroes = [Hero(0, CROSSING_Y, 0) for _ in range(3)]
        s.observe(None, 1.08)
        s.observe(None, 1.16)
        self.assertEqual(s.phase, "finished")
        self.assertEqual(s.results.table.end_reason.tolist(), [1])

    def test_head_tracking_still_freezes_on_first_miss(self) -> None:
        s = self.session
        s.command("method", "head", 1)
        show_player(s, 1)
        s.command("resume", None, 2)
        s.observe(0.5, 2)
        s.observe(None, 2.08)
        s.observe(0.5, 2.16)
        self.assertEqual((s.game.seconds, s.losses), (0, 1))

    def test_invalid_landmark_ends_a_hold_immediately(self) -> None:
        s = self.session
        s.observe(0.5, 1)
        s.observe(None, 1.08)
        s.observe(float("nan"), 1.16)
        s.observe(0.5, 1.24)
        self.assertAlmostEqual(s.game.seconds, 0.08)
        self.assertEqual(s.losses, 1)

    def test_pause_and_method_change_preserve_game(self) -> None:
        s = self.session
        s.game.catches = 9
        s.game.lives.pop()
        s.observe(0.5, 1)
        s.command("pause", None, 2)
        s.observe(0.5, 4)
        s.command("resume", None, 10)
        s.observe(0.5, 11)
        self.assertEqual(s.game.seconds, 0)
        s.command("method", "head", 12)
        self.assertEqual(s.phase, "calibration")
        self.assertNotIn("resume", s.actions())
        show_player(s, 12)
        self.assertEqual(s.phase, "paused")
        s.command("resume", None, 13)
        s.observe(0.6, 20)
        self.assertEqual((s.game.score, len(s.game.lives), s.changes), (90, 2, 1))
        self.assertEqual(s.game.seconds, 0)

    def test_camera_stop_during_start_and_mode_change_while_off(self) -> None:
        s = Session(self.directory)
        s.command("new", None, 0)
        s.command("pause", None, 0)
        show_player(s, 3)
        self.assertEqual(s.phase, "camera_off")
        s.command("resume", None, 4)
        show_player(s, 4)
        s.game.catches = 10
        s.command("pause", None, 6)
        s.command("method", "head", 7)
        self.assertEqual(s.phase, "camera_off")
        s.command("resume", None, 10)
        show_player(s, 11)
        self.assertEqual(s.phase, "paused")
        s.command("resume", None, 13)
        self.assertEqual(s.phase, "playing")
        self.assertEqual(s.game.seconds, 0)
        s.command("end", None, 13)
        self.assertAlmostEqual(s.results.table.iloc[-1].final_speed, 1.5)

    def test_stale_sample_cannot_define_calibration(self) -> None:
        s = self.session
        s.command("method", "head", 1)
        for i in range(HISTORY_SIZE - 1):
            s.observe(0.2, 2 + i * 0.04)
        s.observe(0.8, 5)  # A long gap starts a fresh run of observations.
        self.assertIsNone(s.controller.centre)
        s.observe(None, 5.1)
        self.assertFalse(s.controller.recent)
        self.assertEqual(s.game.seconds, 0)
        self.assertEqual(len(s.game.lives), 3)
        show_player(s, 6)
        self.assertEqual(s.controller.centre, 0.5)
        self.assertEqual(s.phase, "paused")

    def test_json_dataframe_game_over_restart_and_isolation(self) -> None:
        s = self.session
        other = Session(self.directory)
        s.command("new", None, 2)
        show_player(s, 2)
        s.game.heroes = [Hero(0, CROSSING_Y, 0) for _ in range(4)]
        s.observe(0.5, 4)
        s.observe(0.5, 4.1)
        self.assertEqual(s.phase, "finished")
        s.command("end", None, 5)
        s.command("new", None, 6)
        show_player(s, 6)
        s.command("end", None, 7)
        frame = s.results.table
        self.assertTrue(all(is_numeric_dtype(dtype) for dtype in frame.dtypes))
        self.assertEqual(frame.end_reason.tolist(), [3, 1, 2])
        content = json.loads(s.results.path.read_text())
        self.assertEqual(frame.to_dict("records"), content)
        self.assertEqual(s.snapshot(export=True)["download"], content)
        self.assertEqual(content[1]["remaining_lives"], 0)
        self.assertEqual(other.phase, "idle")
        self.assertTrue(other.results.table.empty)
        self.assertNotEqual(s.results.path, other.results.path)
        self.assertEqual(list(self.directory.iterdir()), [s.results.path])

    def test_save_failure_keeps_downloadable_results(self) -> None:
        self.session.results.path = self.directory / "blocked" / "session.json"
        self.session.results.path.parent.write_text("occupied")
        self.session.command("end", None, 2)
        state = self.session.snapshot(export=True)
        self.assertIn("Could not save", state["message"])
        self.assertEqual(len(state["download"]), 1)
