import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import qwen_freeze_a_four_step_synthetic as four


class FourStepSyntheticTests(unittest.TestCase):
    def test_exact_published_fixture_and_disjoint_groups(self):
        fixture = json.loads(four.read_exact("qwen-four-step-synthetic-fixture.json", four.FIXTURE))
        self.assertEqual(tuple(2 * len(shard) for shard in fixture), four.two.padded.COUNTS)
        self.assertEqual(len({tuple(row[1:]) for shard in fixture for row in shard}), 5)
        for shard in fixture:
            for code, hu, en in shard:
                self.assertIn(code, four.v1.pilot.LABEL_CODES)
                self.assertTrue(hu and en and hu != en)

    def test_changed_fixture_stops_before_loading_model(self):
        names = ("qwen-one-step-control.md", "qwen-padded-one-step-control.md", "qwen-two-step-control.md",
                 "qwen-four-step-synthetic-control.md", "qwen-four-step-synthetic-fixture.json")
        with tempfile.TemporaryDirectory() as work:
            scratch = Path(work)
            for name in names:
                original = (four.v1.WORK / name).read_bytes()
                (scratch / name).write_bytes(original + (b"\n" if name.endswith(".json") else b""))
            with patch.object(four.v1, "WORK", scratch), patch.object(four.v1.linux, "load_pinned_cpu") as load:
                with self.assertRaises(four.v1.ref.CheckError):
                    four.measure(Path("missing-model"), {})
                load.assert_not_called()


if __name__ == "__main__":
    unittest.main()
