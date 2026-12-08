"""Count public Wikimedia translation metadata without reading article text."""

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

ID = re.compile(r"[1-9][0-9]{0,20}")
STAMP = re.compile(r"[0-9]{14}")
LIMIT = 1_500_000
DIRECTIONS = {("en", "hu"), ("hu", "en")}
FLOOR = 2022  # Inventory screen only: after the original FLORES-101 publication year.


def unique_object(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("ambiguous response")
    return result


def page(raw):
    obj = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(obj, dict) or "error" in obj or "warnings" in obj:
        raise ValueError("invalid or upstream error response")
    result = obj.get("result")
    if not isinstance(result, dict):
        raise ValueError("missing translation metadata")
    rows = result.get("translations")
    if not isinstance(rows, list) or len(rows) > 500:
        raise ValueError("invalid translation page size")
    return rows


def title_key(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 512:
        raise ValueError("bad article title")
    return " ".join(unicodedata.normalize("NFC", text).replace("_", " ").casefold().split())


def summarize(raw_pages, direction):
    if direction not in DIRECTIONS or not 1 <= len(raw_pages) <= 4:
        raise ValueError("unsupported language pair or number of pages")
    by_year = Counter()
    seen = set()
    source_origins = set()
    recent_sources = set()
    recent_pair_keys = set()
    missing_origins = 0
    repeat_records = 0

    for raw in raw_pages:
        if len(raw) > LIMIT:
            raise ValueError("metadata response too large")
        for item in page(raw):
            if not isinstance(item, dict):
                raise ValueError("bad translation row")
            lang_pair = item.get("sourceLanguage"), item.get("targetLanguage")
            refs = tuple(item.get(k) for k in ("translationId", "sourceRevisionId", "targetRevisionId"))
            if (lang_pair != direction or not isinstance(refs[0], str) or not ID.fullmatch(refs[0])
                    or any(not isinstance(v, str) or (v != "0" and not ID.fullmatch(v)) for v in refs[1:])):
                raise ValueError("unexpected direction or revision identifier")
            timestamp = item.get("publishedDate")
            if not isinstance(timestamp, str) or not STAMP.fullmatch(timestamp):
                raise ValueError("invalid publication timestamp")
            year = datetime.strptime(timestamp, "%Y%m%d%H%M%S").year
            if refs[0] in seen:
                raise ValueError("repeated translation id across pages")
            seen.add(refs[0])
            by_year[year] += 1
            titles = item.get("sourceTitle"), item.get("targetTitle")
            if "0" in refs[1:] or "" in titles:
                missing_origins += 1
                continue
            source, target = map(title_key, titles)
            if source in source_origins:
                repeat_records += 1
            source_origins.add(source)
            if year >= FLOOR:
                recent_sources.add(source)
                recent_pair_keys.add((source, target))

    return {
        "direction": "-".join(direction),
        "page_sha256": [hashlib.sha256(raw).hexdigest() for raw in raw_pages],
        "records": len(seen), "publication_year_counts": dict(sorted(by_year.items())),
        "missing_origin_records": missing_origins, "duplicates_by_source_title": repeat_records,
        "distinct_source_titles_with_revisions": len(source_origins),
        "publication_year_floor": FLOOR, "later_source_title_count": len(recent_sources),
        "later_title_pair_count": len(recent_pair_keys),
        "proven_origin_independence": False, "training_contamination_ruled_out": False,
        "topic_or_translation_qa": False, "article_text_read": False, "model_scored": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direction", choices=("en-hu", "hu-en"))
    parser.add_argument("metadata_json", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        if not 1 <= len(args.metadata_json) <= 4:
            raise ValueError("too many metadata pages")
        raw = []
        for path in args.metadata_json:
            if not path.is_file() or path.is_symlink():
                raise ValueError("metadata file must be regular")
            with path.open("rb") as stream:
                raw.append(stream.read(LIMIT + 1))
        report = summarize(raw, tuple(args.direction.split("-")))
    except (OSError, ValueError):
        print("translation inventory rejected an invalid metadata response", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
