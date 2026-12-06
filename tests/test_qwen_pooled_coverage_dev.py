import hashlib
import unittest

from tools import qwen_pooled_coverage_dev as coverage


class QwenPooledCoverageTests(unittest.TestCase):
    def setUp(self):
        self.topics = {1000 * cls + i: topic
                       for cls, topic in enumerate(coverage.pilot.LABEL_CODES.values())
                       for i in range(12)}

    def test_blocks_are_balanced_disjoint_and_first_is_old_recipe(self):
        groups = coverage.coverage_groups(self.topics)
        self.assertEqual(groups[0], coverage.multi.balanced_groups(self.topics))
        self.assertEqual(groups, coverage.coverage_groups(dict(reversed(list(self.topics.items())))))
        self.assertEqual(len({i for block in groups for shard in block for i in shard}), 56)
        for block in groups:
            self.assertEqual([len(s) for s in block], [7, 7])
            for shard in block:
                self.assertEqual({self.topics[i] for i in shard}, coverage.pilot.audit.LABELS)

    def test_underfilled_stratum_is_not_silently_removed(self):
        tiny = {i: topic for i, topic in self.topics.items() if i % 1000 < 6}
        with self.assertRaisesRegex(ValueError, "stratum"):
            coverage.coverage_groups(tiny)

    def test_fixed_recipe_schedule_preserves_steps_and_first_block(self):
        recipe = coverage.one.WORK / "qwen-pooled-coverage-dev.md"
        self.assertEqual(hashlib.sha256(recipe.read_bytes()).hexdigest(), coverage.RECIPE_SHA256)
        self.assertEqual(coverage.BLOCKS, {"narrow": (0,) * 8, "broad": (0, 1, 2, 3) * 2})
        self.assertEqual({len(s) for s in coverage.BLOCKS.values()}, {len(coverage.dose.RATES)})
