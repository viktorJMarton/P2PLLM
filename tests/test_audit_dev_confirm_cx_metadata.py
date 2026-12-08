import json
import unittest

from tools import audit_dev_confirm_cx_metadata as audit


def row(identity, *, source="Invented title", revision="10", year="2022"):
    return {"translationId": str(identity), "sourceTitle": source, "targetTitle": f"Cím {identity}",
            "sourceLanguage": "hu", "targetLanguage": "en", "sourceRevisionId": revision,
            "targetRevisionId": "11", "publishedDate": year + "0101000000"}


def page(*rows):
    return json.dumps({"batchcomplete": "", "result": {"translations": rows}}).encode()


class CxInventoryTests(unittest.TestCase):
    def test_metadata_counts_never_emit_titles(self):
        r = audit.summarize([page(row(1), row(2, source="invented_title"),
                                  row(3, source="Older", year="2019"), row(4, revision="0"),
                                  row(5, source="")), page()], ("hu", "en"))
        self.assertEqual(r["records"], 5)
        self.assertEqual(r["missing_origin_records"], 2)
        self.assertEqual(r["later_source_title_count"], 1)
        self.assertEqual(r["later_title_pair_count"], 2)
        self.assertEqual(r["duplicates_by_source_title"], 1)
        self.assertEqual(r["publication_year_counts"], {2019: 1, 2022: 4})
        self.assertNotIn("Invented title", json.dumps(r))
        self.assertFalse(r["proven_origin_independence"])

    def test_repeated_pages_wrong_direction_and_error_fail(self):
        for pages, direction in (([page(row(1))]*2, ("hu", "en")),
                                 ([page(row(1))], ("en", "hu")),
                                 ([b'{"error":{"code":"denied"}}'], ("hu", "en")),
                                 ([b'{"result":{},"result":{}}'], ("hu", "en"))):
            with self.subTest(pages=len(pages), direction=direction), self.assertRaises(ValueError):
                audit.summarize(pages, direction)

    def test_non_numeric_revision_and_invalid_calendar_fail(self):
        for item in (row(1, revision="-1"), row(1) | {"publishedDate": "20220230000000"}):
            with self.assertRaises(ValueError):
                audit.summarize([page(item)], ("hu", "en"))
