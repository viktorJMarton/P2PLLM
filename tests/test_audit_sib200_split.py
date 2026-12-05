import unittest

from tools.audit_sib200_split import LANGUAGES, SPLITS, group_by_split, partition, read_labels

HEADER = b"index_id\tcategory\ttext\n"
SPORT = b"1\tsports\tfixture\n"


class SIB200AuditTests(unittest.TestCase):
    def bilingual(self):
        return {(lang, split): {index: "sports"}
                for lang in LANGUAGES
                for index, split in enumerate(SPLITS)}

    def test_metadata_only(self):
        self.assertEqual(read_labels(HEADER + SPORT), {1: "sports"})

    def test_duplicate_and_invalid_rows_fail(self):
        for raw in (HEADER + SPORT + SPORT, HEADER + b"x\tsports\tfixture\n",
                    HEADER + b"1\tunknown\tfixture\n", HEADER + b"1\tsports\t\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                read_labels(raw)

    def test_bilingual_disagreement_and_cross_split_leak_fail(self):
        discord = self.bilingual()
        discord[LANGUAGES[1], "train"][0] = "travel"
        with self.assertRaisesRegex(ValueError, "bilingual"):
            group_by_split(discord)
        leak = self.bilingual()
        for lang in LANGUAGES:
            leak[lang, "test"] = {0: "sports"}
        with self.assertRaisesRegex(ValueError, "leaked"):
            group_by_split(leak)

    def test_shards_are_disjoint_complete_and_order_invariant(self):
        train = {i: ("sports", "travel")[i % 2] for i in range(7)}
        left, right = partition(train)
        self.assertFalse(left.keys() & right.keys())
        self.assertEqual(left | right, train)
        self.assertEqual([left, right], partition(dict(reversed(list(train.items())))))
        for label in set(train.values()):
            self.assertLessEqual(abs(list(left.values()).count(label) -
                                     list(right.values()).count(label)), 1)
