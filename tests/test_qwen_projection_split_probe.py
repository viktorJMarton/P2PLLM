import hashlib
from pathlib import Path
import tempfile
import unittest

from tools import qwen_projection_split_probe as projection


class ProjectionSplitProbeTests(unittest.TestCase):
    def test_exact_inputs_are_bound_to_frozen_recipe(self):
        recipe = projection.ROOT / "work/WORK-0006-private-shared-learning/qwen-projection-8da4w-split-control.md"
        self.assertEqual(hashlib.sha256(recipe.read_bytes()).hexdigest(), projection.RECIPE)
        self.assertEqual(projection.TARGET, "model.layers.27.self_attn.o_proj.weight")
        self.assertEqual((projection.OUTPUTS, projection.WIDTH, projection.RANK), (1024, 2048, 2))

    def test_basis_rows_expose_b_columns_independently(self):
        a = [[(1 - 2 * ((k >> r) & 1)) / 32 for k in range(projection.WIDTH)] for r in range(2)]
        covariance = [[sum(x*y for x, y in zip(l, r, strict=True)) for r in a] for l in a]
        self.assertEqual(covariance, [[2, 0], [0, 2]])

    def test_projection_pte_cap_does_not_change_default_guard(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "projection.pte"
            fake = b"\0" * ((1 << 20) + 1)
            p.write_bytes(fake)
            expected = projection.xnn.fingerprint(fake)
            with self.assertRaises(projection.xnn.ProbeError):
                projection.xnn.checked_bytes(p, expected)
            self.assertEqual(projection.xnn.checked_bytes(p, expected, max_bytes=projection.PTE_LIMIT), fake)
