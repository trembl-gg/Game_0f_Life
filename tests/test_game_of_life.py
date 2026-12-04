import unittest
from unittest.mock import Mock, patch

from Project import GameOfLife


class FakeWindow:
    def __init__(self):
        self.callbacks = {}
        self.next_id = 0

    def after(self, delay, callback):
        self.next_id += 1
        self.callbacks[self.next_id] = (delay, callback)
        return self.next_id

    def after_cancel(self, callback_id):
        del self.callbacks[callback_id]

    def tick(self):
        callback_id = next(iter(self.callbacks))
        _, callback = self.callbacks.pop(callback_id)
        callback()


class GameOfLifeTests(unittest.TestCase):
    def setUp(self):
        self.game = GameOfLife.__new__(GameOfLife)
        self.game.board = [0] * 2025
        self.game.is_running = False
        self.game.after_id = None
        self.game.speed = 500
        self.game.max_score = 0
        self.game.WINDOW = FakeWindow()
        self.game.update_cell_colors = Mock()
        self.game.update_score = Mock()

    def test_cells_do_not_wrap_around_grid_edges(self):
        self.game.board[44] = 1
        self.game.board[46] = 1
        # The rightmost cell in row 0 is not a neighbor of (row 1, col 0).
        self.assertEqual(self.game.count_neighbors(45), 1)
        self.assertEqual(self.game.count_neighbors(0), 1)

    def test_blinker_advances_one_generation(self):
        for i in (46, 47, 48):
            self.game.board[i] = 1
        self.game.start_game()
        self.game.WINDOW.tick()
        live_cells = {i for i, alive in enumerate(self.game.board) if alive}
        self.assertEqual(live_cells, {2, 47, 92})
        self.assertEqual(len(self.game.WINDOW.callbacks), 1)

    def test_start_resume_pause_and_speed_keep_single_timer(self):
        self.game.start_game()
        self.game.start_game()
        self.game.resume_game()
        self.assertEqual(len(self.game.WINDOW.callbacks), 1)
        self.game.update_speed("250")
        self.assertEqual(len(self.game.WINDOW.callbacks), 1)
        self.assertEqual(self.game.WINDOW.callbacks[self.game.after_id][0], 250)
        self.game.pause_game()
        self.assertEqual(self.game.WINDOW.callbacks, {})

    @patch("Project.showwarning")
    def test_last_generation_is_drawn_before_stopping(self, warning):
        self.game.board[46] = 1
        self.game.start_game()
        self.game.WINDOW.tick()
        self.assertFalse(any(self.game.board))
        self.game.update_cell_colors.assert_called_once()
        self.game.update_score.assert_called_once()
        self.assertFalse(self.game.is_running)
        self.assertEqual(self.game.WINDOW.callbacks, {})
        warning.assert_called_once()

    def test_clear_cancels_pending_tick_and_reuses_canvas(self):
        self.game.board[46] = 1
        self.game.start_game()
        self.game.reset_game()
        self.assertFalse(any(self.game.board))
        self.assertFalse(self.game.is_running)
        self.assertEqual(self.game.WINDOW.callbacks, {})
        self.game.update_cell_colors.assert_called_once()
        self.game.update_score.assert_called_once()
