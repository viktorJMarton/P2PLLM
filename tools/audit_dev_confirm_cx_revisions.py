"""Join a bounded HU→EN CX inventory to exact revision metadata, without text."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import audit_dev_confirm_cx_metadata as cx

# First full UTC date after the published immutably pinned Qwen revision.
# This is a conservative publication screen, not a training-data cutoff.
CUTOFF = datetime(2025, 7, 27, tzinfo=timezone.utc)
CX_SHA = "4c570d50143e1812e00fa879bd865ba3f5dac91be1f6bb139bf5e60a01cce04f"


def inventory(raw):
    cx.summarize([raw], ("hu", "en"))
    for row in cx.page(raw):
        published = datetime.strptime(row["publishedDate"], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        if published >= CUTOFF:
            yield int(row["sourceRevisionId"]), int(row["targetRevisionId"]), published


def nonnegative_int(value):
    return type(value) is int and value >= 0


def revision_lookup(responses, expected):
    by_id = {}
    for raw in responses:
        envelope = json.loads(raw, object_pairs_hook=cx.unique_object)
        if (not isinstance(envelope, dict) or set(envelope) != {"batchcomplete", "query"}
                or envelope["batchcomplete"] is not True):
            raise ValueError("unrecognized or incomplete revision response")
        results = envelope["query"]
        if not isinstance(results, dict) or set(results) - {"pages", "badrevids"}:
            raise ValueError("unexpected revision fields")

        def insert(key, value):
            if type(key) is not int or key not in expected or key in by_id:
                raise ValueError("unexpected or repeated revision ID")
            by_id[key] = value

        for missing in results.get("badrevids", {}).values():
            if set(missing) != {"revid", "missing"} or missing["missing"] is not True:
                raise ValueError("unexpected absent revision metadata")
            insert(missing["revid"], None)
        for page in results.get("pages", []):
            if (set(page) != {"pageid", "ns", "title", "revisions"}
                    or not nonnegative_int(page["pageid"]) or not page["pageid"]
                    or not nonnegative_int(page["ns"]) or not page["revisions"]):
                raise ValueError("unexpected page metadata")
            for row in page["revisions"]:
                if set(row) != {"revid", "parentid", "timestamp"} or not nonnegative_int(row["parentid"]):
                    raise ValueError("unexpected revision metadata")
                timestamp = datetime.strptime(row["timestamp"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                insert(row["revid"], (page["pageid"], page["ns"], timestamp, row["parentid"]))
    if set(by_id) != expected:
        raise ValueError("one or more requested revisions unaccounted for")
    return by_id


def summarize(raw, source_responses, target_responses):
    rows = list(inventory(raw))
    src = revision_lookup(source_responses, {source for source, _, _ in rows if source})
    tgt = revision_lookup(target_responses, {target for _, target, _ in rows if target})
    source_pages, target_pages, pairs = set(), set(), set()
    absent = nonarticle = older = newer_than_translation = 0
    both_parent_zero = 0
    for hs, et, published in rows:
        a, b = src.get(hs), tgt.get(et)
        if a is None or b is None:
            absent += 1
        elif a[1] or b[1]:
            nonarticle += 1
        elif min(a[2], b[2]) < CUTOFF:
            older += 1
        elif max(a[2], b[2]) > published:
            newer_than_translation += 1
        else:
            source_pages.add(a[0])
            target_pages.add(b[0])
            pairs.add((a[0], b[0]))
            both_parent_zero += a[3] == b[3] == 0
    bound = min(len(source_pages), len(target_pages))
    return {
        "publication_date_floor": CUTOFF.isoformat(), "translation_date_matches": len(rows),
        "unresolved_pair_records": absent, "nonarticle_pair_records": nonarticle,
        "revision_precedes_cutoff": older, "revision_follows_recorded_publication": newer_than_translation,
        "matched_records_with_both_parent_ids_zero": both_parent_zero,
        "distinct_source_page_ids": len(source_pages), "distinct_target_page_ids": len(target_pages),
        "distinct_page_pairs": len(pairs),
        "upper_bound_if_neither_edition_page_is_reused": bound,
        "optimistic_bound_if_all_unresolved_are_unique_eligible_pairs": bound + absent,
        "training_contamination_ruled_out": False, "independent_origins_verified": False,
        "topic_or_translation_qa": False, "article_text_read": False, "model_scored": False,
    }


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular metadata snapshot")
    with path.open("rb") as stream:
        raw = stream.read(cx.LIMIT + 1)
    if len(raw) > cx.LIMIT:
        raise ValueError("oversized metadata snapshot")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cx_snapshot", type=Path)
    parser.add_argument("--hu", type=Path, nargs="+", required=True)
    parser.add_argument("--en", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    try:
        if not (1 <= len(args.hu) <= 5 and 1 <= len(args.en) <= 5):
            raise ValueError("too many response batches")
        raw = read(args.cx_snapshot)
        if hashlib.sha256(raw).hexdigest() != CX_SHA:
            raise ValueError("translation snapshot changed")
        result = summarize(raw, [read(p) for p in args.hu], [read(p) for p in args.en])
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print("revision inventory rejected an incomplete or invalid snapshot", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
