#!/usr/bin/env python3
"""Verify a pinned local SIB-200 pilot; report counts and digests, never text."""
import argparse
import csv
import hashlib
import io
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

REVISION = "38977a667f6fc264d5c26ec57a01e16db040b358"
LANGUAGES = ("eng_Latn", "hun_Latn")
SPLITS = ("train", "dev", "test")
SHARD_SALT = "p2pllm-sib200-pilot-v1"
FILE_DIGESTS = {
    ("eng_Latn", "train"): "056c2989673d0724cb27edb0d9ee5c6305b2548c17f9fd8f2092f40c98ac0156",
    ("eng_Latn", "dev"): "48fe23ed3c66e6978c6cdeff3f661ab9ea6451001d967e23d94796b009777181",
    ("eng_Latn", "test"): "fd7012f846f5a8caead1e7419023d64a28351893f3d9c7ebcde4c5481ca5d326",
    ("hun_Latn", "train"): "6804ae2de4b536385b9fb98af03676f1b6914603ac4b497982a30f2f37103a07",
    ("hun_Latn", "dev"): "6e7dc01d3d0f7299302e64004e935a7b82b641face80e3ddb2ba9118763b4db2",
    ("hun_Latn", "test"): "1b5aca9cd13b39b8bd661d48af021dcc48bbf17bfd395a12269c016995deb83b",
}
LABELS = {
    "science/technology", "travel", "politics", "sports", "health",
    "entertainment", "geography",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_labels(raw):
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), delimiter="\t")
    if rows.fieldnames != ["index_id", "category", "text"]:
        raise ValueError("unexpected SIB-200 columns")
    labels = {}
    for row in rows:
        try:
            index = int(row["index_id"])
        except (ValueError, TypeError):
            raise ValueError("invalid FLORES index") from None
        if index < 0 or index in labels:
            raise ValueError("invalid or duplicate FLORES index")
        if row["category"] not in LABELS or not row["text"] or None in row:
            raise ValueError("invalid SIB-200 row")
        labels[index] = row["category"]
    if not labels:
        raise ValueError("empty split")
    return labels


def group_by_split(corpus):
    groups = {}
    for split in SPLITS:
        expected = corpus[LANGUAGES[0], split]
        if any(corpus[lang, split] != expected for lang in LANGUAGES[1:]):
            raise ValueError(f"bilingual groups or labels differ in {split}")
        groups[split] = expected
    for a, b in itertools.combinations(SPLITS, 2):
        if groups[a].keys() & groups[b].keys():
            raise ValueError(f"FLORES group leaked across {a}/{b}")
    return groups


def partition(train):
    by_label = defaultdict(list)
    for index, label in train.items():
        by_label[label].append(index)
    clients = [{}, {}]
    rotate = 0
    for label, grouped in sorted(by_label.items()):
        ordered = sorted(grouped, key=lambda i: (sha(f"{SHARD_SALT}:{i}".encode()), i))
        for i, index in enumerate(ordered):
            clients[(rotate + i) % 2][index] = label
        rotate = (rotate + len(ordered)) % 2
    return clients


def summarize(labels):
    return {
        "groups": len(labels),
        "id_sha256": sha("".join(f"{i}\n" for i in sorted(labels)).encode("ascii")),
        "label_groups": dict(sorted(Counter(labels.values()).items())),
    }


def audit(root):
    corpus = {}
    for (lang, split), expected in FILE_DIGESTS.items():
        raw = (root / lang / f"{split}.tsv").read_bytes()
        if sha(raw) != expected:
            raise ValueError(f"unexpected file digest for {lang}/{split}")
        corpus[lang, split] = read_labels(raw)
    groups = group_by_split(corpus)
    return {
        "revision": REVISION,
        "languages": list(LANGUAGES),
        "shard_algorithm": SHARD_SALT,
        "splits": {split: summarize(labels) for split, labels in groups.items()},
        "clients": [summarize(labels) for labels in partition(groups["train"])],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    try:
        report = audit(parser.parse_args().data_root)
    except (OSError, ValueError) as error:
        parser.exit(2, f"audit failed: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
