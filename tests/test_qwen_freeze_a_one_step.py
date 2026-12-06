import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tools import qwen_freeze_a_one_step as control


class QwenOneStepTests(unittest.TestCase):
    def test_exact_frozen_recipe_and_basis(self):
        raw = (control.WORK / "qwen-one-step-control.md").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), control.RECIPE_SHA256)
        a = b"".join(struct.pack("<f", (-1 if i & (1 << r) else 1) / 32)
                     for r in range(2) for i in range(2048))
        self.assertEqual(hashlib.sha256(a).hexdigest(), control.A_SHA256)
        self.assertEqual(hashlib.sha256(bytes(1024 * 2 * 4)).hexdigest(), control.B0_SHA256)

    def test_reads_only_pinned_train_and_rejects_modified_file(self):
        raw = b"index_id\tcategory\ttext\n17\tsports\tSynthetic public text.\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for lang in control.pilot.audit.LANGUAGES:
                dst = root / lang
                dst.mkdir()
                (dst / "train.tsv").write_bytes(raw)
            pins = {(lang, "train"): control.pilot.audit.sha(raw) for lang in control.pilot.audit.LANGUAGES}
            with patch.object(control.pilot.audit, "FILE_DIGESTS", pins):
                labels, texts = control.read_public_train(root)
                self.assertEqual(labels, {17: "sports"})
                self.assertTrue(all(set(text_rows) == {17} for text_rows in texts.values()))
                (root / "hun_Latn/train.tsv").write_bytes(raw + b"\n")
                with self.assertRaisesRegex(ValueError, "training digest"):
                    control.read_public_train(root)

    def test_unequal_shards_keep_language_pairs_and_one_target(self):
        topics = dict.fromkeys(range(10), "sports")
        texts = {lang: dict.fromkeys(topics, "Synthetic training text.") for lang in control.pilot.audit.LANGUAGES}
        encode = lambda x: [ord(c) for c in x]
        ids = control.pilot.label_token_ids(encode, set())
        shards, groups = control.prepare_shards(encode, ids, topics, texts)
        self.assertEqual([len(s) for s in shards], [4, 6])
        self.assertFalse(set(groups[0]) & set(groups[1]))
        for shard, group in zip(shards, groups, strict=True):
            self.assertEqual([(i, lang) for i, lang, _, _ in shard],
                             [(i, lang) for i in group for lang in control.pilot.audit.LANGUAGES])
            self.assertTrue(all(target == ids["D"] for _, _, _, target in shard))

    def test_numeric_gates_deny_zero_and_nonfinite(self):
        result = {"reference_l2": 1.0, "relative_l2": 1e-4, "max_abs": 1e-5}
        self.assertTrue(control.within_limits(result))
        self.assertFalse(control.within_limits({**result, "reference_l2": 0.0}))
        self.assertFalse(control.within_limits({**result, "reference_l2": float("inf")}))
        self.assertFalse(control.within_limits({**result, "max_abs": float("nan")}))
        self.assertFalse(control.within_limits({**result, "relative_l2": 1e-3}))


if __name__ == "__main__":
    unittest.main()
