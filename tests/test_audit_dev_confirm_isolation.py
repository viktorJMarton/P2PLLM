import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import audit_dev_confirm_isolation as audit


def group(key, en="Quiet orchids grow beside the covered footbridge.",
          hu="Csendes orchideák nőnek a fedett gyaloghíd mellett.", cluster=None):
    return {"group": key, "source_cluster": cluster or audit.sha(key.encode()),
            "label": "travel", "translations": {"eng_Latn": en, "hun_Latn": hu}}


def parse(*groups):
    return audit.read_candidate(json.dumps(groups).encode())


class DevConfirmIsolationTests(unittest.TestCase):
    def test_exact_unicode_and_near_confirm(self):
        for a,b in (("ＴＨＥ café!", "the cafe\u0301"), ("Árvíz-tűrő", "árvíz tűrő")):
            self.assertTrue(audit.overlaps(audit.signature(a), audit.signature(b)))
        a = "The ancient stone pathway curves gently through the quiet orchard below."
        b = a.replace("orchard", "orchards")
        self.assertNotEqual(audit.normalized(a), audit.normalized(b))
        self.assertTrue(audit.overlaps(audit.signature(a), audit.signature(b)))
        self.assertFalse(audit.overlaps(audit.signature("Quiet"), audit.signature("Quieter")))

    def test_match_counts_unique_groups_not_rows(self):
        a = group("a")
        b = group("b")
        c = group("c", "Unmarked boxes waited outside the ceramics studio.",
                  "Jelöletlen dobozok vártak a kerámiaműhely előtt.", cluster=a["source_cluster"])
        sigs = [audit.signature(t) for t in a["translations"].values()]
        self.assertEqual(audit.screen(parse(a,b,c), {"train": sigs*2, "dev": []}),
                         {"train_matched_groups": 2, "dev_matched_groups": 0,
                          "repeated_source_groups": 2, "repeated_text_groups": 2})

    def test_invalid_cohorts_and_duplicate_json_fields(self):
        a = group("a")
        for data in ([a,a], [a | {"source_cluster": "none"}], [a | {"translations": {}}],
                     [a | {"label": []}], [a | {"translations": {"hun_Latn": "!", "eng_Latn": True}}]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse(*data)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.read_candidate(b'[{"group":"a","group":"b"}]')

    def test_reference_reads_only_pinned_train_and_dev(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins = {}
            for lang in audit.sib.LANGUAGES:
                (root/lang).mkdir()
                for index, split in enumerate(("train","dev"), start=1):
                    raw = f"index_id\tcategory\ttext\n{index}\ttravel\tText {lang} {split}\n".encode()
                    path = root/lang/f"{split}.tsv"
                    path.write_bytes(raw)
                    pins[lang,split] = audit.sha(raw)
            with patch.object(audit.sib,"FILE_DIGESTS",pins):
                self.assertEqual({k:len(v) for k,v in audit.read_reference(root).items()},
                                 {"train":2,"dev":2})
                path = root/"eng_Latn"/"dev.tsv"
                path.write_bytes(b"other bytes")
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    audit.read_reference(root)
                path.unlink()
                path.symlink_to(root/"eng_Latn"/"train.tsv")
                with self.assertRaisesRegex(ValueError, "redirect"):
                    audit.read_reference(root)

    def test_clean_screen_is_only_no_detected_overlap(self):
        stats = audit.screen(parse(group("a")), {"train": [audit.signature("A car turned.")],
                                                "dev": [audit.signature("A plane flew.")]})
        self.assertEqual(set(stats.values()), {0})


if __name__ == "__main__":
    unittest.main()
