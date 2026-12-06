from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import qwen_sib200_dev_baseline as baseline
from tools import sib200_pilot as pilot


class DevBaselineTests(unittest.TestCase):
    def test_reads_only_pinned_dev_and_rejects_mismatched_hash(self):
        data = b"index_id\tcategory\ttext\n17\tsports\tSynthetic text.\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for lang in pilot.audit.LANGUAGES:
                dst = root / lang
                dst.mkdir()
                (dst / "dev.tsv").write_bytes(data)
            pins = {(lang, "dev"): pilot.audit.sha(data) for lang in pilot.audit.LANGUAGES}
            with patch.object(pilot.audit, "FILE_DIGESTS", pins), \
                 patch.object(baseline, "WORK_DEV_GROUPS", 1), \
                 patch.object(baseline, "DEV_IDS_SHA", pilot.audit.sha(b"17\n")):
                groups, rows = baseline.read_dev(root)
                self.assertEqual(groups, {17: "D"})
                self.assertEqual(set(rows), set(pilot.audit.LANGUAGES))
                (root / pilot.audit.LANGUAGES[1] / "dev.tsv").write_bytes(data + b"\n")
                with self.assertRaisesRegex(ValueError, "unexpected dev file digest"):
                    baseline.read_dev(root)

    def test_aggregate_metrics_do_not_emit_text_or_predicted_codes(self):
        groups = dict(enumerate(pilot.CODES))
        rows = {lang: {i: f"SYNTHETIC_CANARY_{label}" for i, label in groups.items()}
                for lang in pilot.audit.LANGUAGES}
        score = baseline.score_dev(groups, rows, lambda _lang, text: text[-1])
        self.assertNotIn("CANARY", str(score))
        for lang in pilot.audit.LANGUAGES:
            self.assertEqual(set(score[lang]), {"macro_f1", "accuracy", "correct", "rows", "classified_codes_sha256"})
            self.assertEqual(score[lang]["macro_f1"], 1)
            self.assertEqual(score[lang]["accuracy"], 1)
        rows[pilot.audit.LANGUAGES[0]].pop(0)
        with self.assertRaisesRegex(ValueError, "bilingual dev group missing"):
            baseline.score_dev(groups, rows, lambda _lang, text: text[-1])


if __name__ == "__main__":
    unittest.main()
