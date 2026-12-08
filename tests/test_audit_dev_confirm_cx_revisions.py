import json
import unittest

from tools import audit_dev_confirm_cx_revisions as revisions


def encode(value):
    return json.dumps(value).encode()


def cx(*revision_pairs):
    return encode({"result": {"translations": [
        {"translationId": str(i+1), "sourceTitle": f"Forrás {i}", "targetTitle": f"Target {i}",
         "sourceLanguage": "hu", "targetLanguage": "en", "publishedDate": "20250801000000",
         "sourceRevisionId": str(source), "targetRevisionId": str(target)}
        for i, (source, target) in enumerate(revision_pairs)
    ]}})


def page(pageid, revision, date="2025-07-28", namespace=0):
    return {"pageid": pageid, "ns": namespace, "title": f"Page {pageid}",
            "revisions": [{"revid": revision, "parentid": revision-1, "timestamp": date+"T00:00:00Z"}]}


def batch(*pages, missing=None):
    query = {"pages": pages}
    if missing is not None:
        query["badrevids"] = {str(missing): {"revid": missing, "missing": True}}
    return encode({"batchcomplete": True, "query": query})


class CxRevisionAuditTests(unittest.TestCase):
    def test_strict_revision_join_excludes_old_missing_nonarticle_and_late(self):
        r = revisions.summarize(
            cx((1, 21), (2, 22), (3, 23), (4, 24), (5, 25), (6, 26)),
            [batch(page(10, 1), page(10, 2), page(12, 3, "2025-07-26"), page(14, 5, namespace=2),
                   page(15, 6), missing=4)],
            [batch(*(page(20+i, 21+i, "2025-08-03" if i==5 else "2025-07-28") for i in range(6)))],
        )
        self.assertEqual(r["distinct_page_pairs"], 2)
        self.assertEqual(r["upper_bound_if_neither_edition_page_is_reused"], 1)
        self.assertEqual(r["optimistic_bound_if_all_unresolved_are_unique_eligible_pairs"], 2)
        self.assertEqual(r["unresolved_pair_records"], 1)
        self.assertEqual(r["revision_precedes_cutoff"], 1)
        self.assertEqual(r["revision_follows_recorded_publication"], 1)
        self.assertEqual(r["nonarticle_pair_records"], 1)
        self.assertFalse(r["training_contamination_ruled_out"])
        self.assertNotIn("Page 10", json.dumps(r))

    def test_missing_extra_duplicate_and_content_fail_closed(self):
        extra = page(10, 1)
        extra["revisions"][0]["content"] = "not accepted"
        for pages in ([batch()], [batch(page(10, 2))], [batch(page(10, 1))]*2, [batch(extra)]):
            with self.subTest(pages=len(pages)), self.assertRaises(ValueError):
                revisions.revision_lookup(pages, {1})
