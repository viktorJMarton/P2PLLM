#!/usr/bin/env python3
"""Screen a proposed bilingual confirmation cohort without opening SIB-200 test."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import audit_sib200_split as sib

FILE_LIMIT = 1024 * 1024
GROUP_LIMIT = 256
ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
DIGEST = re.compile(r"[a-f0-9]{64}")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pinned(path, pin):
    if not DIGEST.fullmatch(pin) or not path.is_file():
        raise ValueError("invalid pinned input")
    with path.open("rb") as stream:
        raw = stream.read(FILE_LIMIT + 1)
    if len(raw) > FILE_LIMIT or sha(raw) != pin:
        raise ValueError("input length or digest mismatch")
    return raw


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate candidate field")
        result[key] = value
    return result


def normalized(text):
    if not isinstance(text, str) or not 1 <= len(text) <= 2000:
        raise ValueError("unsupported text length")
    folded = unicodedata.normalize("NFKC", text).casefold()
    clean = "".join(c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
                    for c in unicodedata.normalize("NFKC", folded))
    result = " ".join(clean.split())
    if not result:
        raise ValueError("empty normalized text")
    return result


def grams(text):
    return frozenset(text[i:i+5] for i in range(len(text)-4))


def overlaps(left, right):
    if left[0] == right[0]:
        return True
    a, b = left[1], right[1]
    # At least ten distinct 5-grams and exact integer arithmetic: Jaccard >= .85.
    if min(len(a), len(b)) < 10 or 20 * min(len(a), len(b)) < 17 * max(len(a), len(b)):
        return False
    shared = len(a & b)
    return 20 * shared >= 17 * (len(a) + len(b) - shared)


def signature(text):
    text = normalized(text)
    return text, grams(text)


def read_reference(root):
    by_split = {}
    train_ids = set()
    for split in ("train", "dev"):
        groups = None
        docs = []
        for lang in sib.LANGUAGES:
            path = root / lang / f"{split}.tsv"
            if path.resolve() != root.resolve() / lang / path.name:
                raise ValueError("reference path must not redirect to another split")
            raw = read_pinned(path, sib.FILE_DIGESTS[lang, split])
            labels = sib.read_labels(raw)
            if groups is not None and groups != labels:
                raise ValueError("reference languages are not paired")
            groups = labels
            rows = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), delimiter="\t")
            docs.extend(signature(row["text"]) for row in rows)
        if split == "train":
            train_ids = set(groups)
        elif train_ids.intersection(groups):
            raise ValueError("reference groups overlap")
        by_split[split] = docs
    return by_split


def read_candidate(raw):
    rows = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(rows, list) or not 1 <= len(rows) <= GROUP_LIMIT:
        raise ValueError("invalid confirmation group count")
    result = []
    ids = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"group", "source_cluster", "label", "translations"}:
            raise ValueError("invalid candidate group fields")
        key, cluster, label, translations = (row[k] for k in ("group", "source_cluster", "label", "translations"))
        if not isinstance(key, str) or not ID.fullmatch(key) or key in ids:
            raise ValueError("invalid or duplicate candidate group")
        if not isinstance(cluster, str) or not DIGEST.fullmatch(cluster):
            raise ValueError("missing canonical source cluster fingerprint")
        if not isinstance(label, str) or label not in sib.LABELS:
            raise ValueError("unknown topic")
        if not isinstance(translations, dict) or set(translations) != set(sib.LANGUAGES):
            raise ValueError("candidate group must have both configured languages exactly once")
        ids.add(key)
        result.append((cluster, [signature(translations[lang]) for lang in sib.LANGUAGES]))
    return result


def screen(candidate, references):
    refs = {split: [any(overlaps(doc, orig) for doc in pair for orig in origs)
                    for _, pair in candidate] for split, origs in references.items()}
    text_collision, source_collision = set(), set()
    for i, (cluster, left) in enumerate(candidate):
        for j in range(i):
            old_cluster, right = candidate[j]
            if cluster == old_cluster:
                source_collision.update((i, j))
            if any(overlaps(a, b) for a in left for b in right):
                text_collision.update((i, j))
    result = {f"{split}_matched_groups": sum(hits) for split, hits in refs.items()}
    result.update(repeated_source_groups=len(source_collision), repeated_text_groups=len(text_collision))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sib200_root", type=Path)
    parser.add_argument("candidate_json", type=Path)
    parser.add_argument("--candidate-sha256", required=True)
    parsed = parser.parse_args()
    try:
        # Never open reference test files, derive content from train/dev digests only.
        if (parsed.candidate_json.resolve().suffix != ".json" or
                parsed.candidate_sha256 in sib.FILE_DIGESTS.values()):
            raise ValueError("the candidate must be a separate JSON input")
        raw = read_pinned(parsed.candidate_json, parsed.candidate_sha256)
        candidate = read_candidate(raw)
        reference = read_reference(parsed.sib200_root)
        hit_counts = screen(candidate, reference)
    except (OSError, ValueError, RuntimeError):
        parser.exit(2, "input rejected: invalid, unreadable or unpinned screening input\n")
    collision = any(hit_counts.values())
    print(json.dumps({
        "schema_version": 1, "status": "overlap_detected" if collision else "screen_clear_only",
        "candidate_sha256": parsed.candidate_sha256, "groups": len(candidate),
        "reference_revision": sib.REVISION, "reference_splits": ["train", "dev"],
        "overlap_counts": hit_counts, "source_independence_verified": False,
        "license_verified": False, "model_scored": False, "locked_test_read": False,
    }, indent=2))
    return 1 if collision else 0


if __name__ == "__main__":
    raise SystemExit(main())
