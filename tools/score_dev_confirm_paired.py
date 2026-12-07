#!/usr/bin/env python3
"""Compute exploratory paired bilingual confirmation metrics from pinned labels."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import audit_dev_confirm_isolation as cohort

LANGUAGES = ("eng_Latn", "hun_Latn")
TOPICS = tuple(sorted(cohort.sib.LABELS))
POSITIONS = {name: i for i, name in enumerate(TOPICS)}
ARMS = ("unchanged_qwen", "candidate", "train_only_nb")
SEED = 20261207
DRAWS = 2000
MIN_PER_TOPIC = 12  # Eligibility floor only; not a power calculation.


def parse(raw):
    obj = json.loads(raw, object_pairs_hook=cohort.unique_object)
    if not isinstance(obj, dict) or set(obj) != {"schema_version", "groups"} or type(obj["schema_version"]) is not int or obj["schema_version"] != 1:
        raise ValueError("unexpected predictions schema")
    rows = obj["groups"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= cohort.GROUP_LIMIT:
        raise ValueError("invalid cohort size")
    groups, origins = {}, set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"group", "source_cluster", "label", "predictions"}:
            raise ValueError("unexpected prediction group")
        key, origin = row["group"], row["source_cluster"]
        if not isinstance(key, str) or not cohort.ID.fullmatch(key) or key in groups:
            raise ValueError("missing or duplicate paired group")
        if not isinstance(origin, str) or not cohort.DIGEST.fullmatch(origin) or origin in origins:
            raise ValueError("missing or repeated source cluster")
        truth, arms = row["label"], row["predictions"]
        if not isinstance(truth, str) or truth not in POSITIONS or not isinstance(arms, dict) or set(arms) != set(ARMS):
            raise ValueError("truth or comparator coverage incomplete")
        outcomes = []
        for lang in LANGUAGES:
            for arm in ARMS:
                pair = arms[arm]
                if not isinstance(pair, dict) or set(pair) != set(LANGUAGES):
                    raise ValueError("missing paired language")
                label = pair[lang]
                if not isinstance(label, str) or label not in POSITIONS:
                    raise ValueError("prediction label outside frozen classes")
                outcomes.append(POSITIONS[label])
        origins.add(origin)
        groups[key] = (POSITIONS[truth], tuple(outcomes))
    return [groups[key] for key in sorted(groups)]


def metrics(rows, *, exact=False):
    support = [0]*len(TOPICS)
    predicted = [[0]*len(TOPICS) for _ in range(len(ARMS)*len(LANGUAGES))]
    correct = [[0]*len(TOPICS) for _ in predicted]
    for label, outcomes in rows:
        support[label] += 1
        for arm, value in enumerate(outcomes):
            predicted[arm][value] += 1
            if label == value:
                correct[arm][value] += 1
    zero = Fraction(0) if exact else 0.0
    return tuple(
        sum((Fraction(2*c, p+a) if exact else 2*c/(p+a)) if p+a else zero
            for c, p, a in zip(cs, ps, support, strict=True)) / len(TOPICS)
        for cs, ps in zip(correct, predicted, strict=True)
    )


def compare(values, baseline_idx):
    return tuple(values[i+1]-values[i+baseline_idx] for i in range(0, len(values), len(ARMS)))


def interval(draws):
    ordered = sorted(draws)
    # Nearest rank, at exactly 2.5% and 97.5% for 2,000 draws.
    return ordered[DRAWS//40-1], ordered[39*DRAWS//40-1]


def score(rows):
    strata = [[row for row in rows if row[0] == i] for i in range(len(TOPICS))]
    count = [len(cluster) for cluster in strata]
    receipt = {"schema_version": 1, "scope": "exploratory_scoring_method_only",
               "groups": len(rows), "label_group_counts": dict(zip(TOPICS, count, strict=True)),
               "seed": SEED, "stratified_paired_draws": DRAWS, "smallest_allowed_class": MIN_PER_TOPIC,
               "independence_verified": False, "release_approved": False, "model_run_by_tool": False}
    if min(count) < MIN_PER_TOPIC:
        return receipt | {"status": "inconclusive_insufficient_class_support"}
    points = metrics(rows, exact=True)
    delta = compare(points, 0)
    mean = sum(delta)/len(LANGUAGES)
    rng = random.Random(SEED)
    distribution = [[], [], []]
    for _ in range(DRAWS):
        resample = [part[rng.randrange(len(part))] for part in strata for _ in range(len(part))]
        left, right = compare(metrics(resample), 0)
        for destination, value in zip(distribution, (left, right, (left+right)/2), strict=True):
            destination.append(value)
    stats = [interval(d) for d in distribution]
    if abs(stats[2][1]-stats[2][0]) <= 1e-12:
        status = "inconclusive_degenerate_mean_interval"
    elif mean >= Fraction(3, 100) and min(delta) >= Fraction(-2, 100) and stats[2][0] > 0:
        status = "exploratory_gate_met"
    else:
        status = "exploratory_gate_not_met"
    return receipt | {
        "status": status,
        "arms_macro_f1": {lang: {arm: float(points[i*len(ARMS)+j]) for j, arm in enumerate(ARMS)}
                          for i, lang in enumerate(LANGUAGES)},
        "candidate_vs_unchanged": {
            name: {"delta": float(val), "descriptive_percentile_interval": bounds}
            for name, val, bounds in zip((*LANGUAGES, "mean"), (*delta, mean), stats, strict=True)
        },
        "candidate_vs_train_only_nb_point_delta": dict(zip(LANGUAGES, map(float, compare(points, 2)), strict=True)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--predictions-sha256", required=True)
    args = parser.parse_args()
    try:
        if args.predictions.resolve().suffix != ".json" or args.predictions_sha256 in cohort.sib.FILE_DIGESTS.values():
            raise ValueError("expected separate locally prepared predictions")
        raw = cohort.read_pinned(args.predictions, args.predictions_sha256)
        receipt = score(parse(raw))
    except (OSError, ValueError, RuntimeError):
        parser.exit(2, "invalid, incomplete or unpinned predictions file\n")
    receipt["predictions_sha256"] = args.predictions_sha256
    print(json.dumps(receipt, indent=2))
    return 0 if receipt["status"] == "exploratory_gate_met" else 1


if __name__ == "__main__":
    raise SystemExit(main())
