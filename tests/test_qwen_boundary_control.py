"""Small checks for residual report semantics without the Qwen weights."""

import unittest

from tools import qwen_full_boundary_control as control


class BoundaryReportTests(unittest.TestCase):
    def test_strict_threshold_first_crossing_for_each_position(self):
        eps = control.ABSOLUTE_THRESHOLD
        rel = control.SCALED_RMS_THRESHOLD
        rows = [
            {"tap": "00/attention_residual", "max_abs": [eps, 2 * eps, 0, 0, 0],
             "scaled_rms": [0, 0, 0, 2 * rel, rel]},
            {"tap": "00/mlp_residual", "max_abs": [2 * eps, 0, 0, 0, 0],
             "scaled_rms": [0, 0, 0, 0, 0]},
            {"tap": "01/attention_residual", "max_abs": [0, 0, 0, 0, 2 * eps],
             "scaled_rms": [0, 0, 0, 0, 2 * rel]},
        ]
        crossings = control.first_crossings(rows)
        self.assertEqual(crossings["max_abs"], [
            {"last_below": rows[0]["tap"], "first_above": rows[1]["tap"], "value": 2 * eps},
            {"last_below": None, "first_above": rows[0]["tap"], "value": 2 * eps},
            None, None,
            {"last_below": rows[1]["tap"], "first_above": rows[2]["tap"], "value": 2 * eps},
        ])
        self.assertEqual(crossings["scaled_rms"], [
            None, None, None,
            {"last_below": None, "first_above": rows[0]["tap"], "value": 2 * rel},
            {"last_below": rows[1]["tap"], "first_above": rows[2]["tap"], "value": 2 * rel},
        ])


if __name__ == "__main__":
    unittest.main()
