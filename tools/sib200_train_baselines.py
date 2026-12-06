"""Audit unchanged Qwen against fixed train-only SIB-200 dev comparators."""

import argparse
from collections import Counter
import json
from math import log
import os
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_sib200_dev_baseline as base
from tools import qwen_freeze_a_one_step as train

pilot = base.pilot
WORK = train.WORK
LOCK = WORK / "sib200-qwen-dev-baseline-20261206.json"
RECIPE = WORK / "sib200-train-baselines-dev-20261206.md"
TRAIN_GROUPS = 701


def grams(text):
    text = unicodedata.normalize("NFC", text)
    text = unicodedata.normalize("NFC", text.casefold())
    normalized = " " + " ".join("".join(
        x if x.isalnum() else " " for x in text).split()) + " "
    return Counter(normalized[i:i+n] for n in (3, 4)
                   for i in range(len(normalized)-n+1))


def majority(docs):
    return max(pilot.CODES, key=docs.__getitem__)


def fit(rows, groups):
    if set(rows) != set(groups) or set(groups.values()) != set(pilot.CODES):
        raise ValueError("unpaired or incomplete training cohorts")
    docs = Counter(groups.values())
    counts = {code: Counter() for code in pilot.CODES}
    for i, label in groups.items():
        counts[label].update(grams(rows[i]))
    vocab = set().union(*(set(x) for x in counts.values()))
    if not vocab:
        raise ValueError("empty train vocabulary")
    total = {c: sum(counts[c].values()) + len(vocab) for c in pilot.CODES}
    prior = {c: log((docs[c]+1)/(len(groups)+len(pilot.CODES))) for c in pilot.CODES}

    def predict(text):
        features = [(key, count) for key, count in sorted(grams(text).items()) if key in vocab]
        out = {c: prior[c] + sum(n*(log(counts[c][k]+1) - log(total[c]))
                                 for k, n in features) for c in pilot.CODES}
        return max(pilot.CODES, key=out.__getitem__)

    return majority(docs), predict, len(vocab)


def class_metrics(labels, codes):
    if set(labels) != set(codes) or not (set(labels.values()) | set(codes.values())) <= set(pilot.CODES):
        raise ValueError("prediction coverage changed")
    actual, classified = Counter(labels.values()), Counter(codes.values())
    tp = Counter(labels[i] for i in labels if labels[i] == codes[i])
    return {c: {"actual": actual[c], "predicted": classified[c], "correct": tp[c],
                "precision": tp[c]/classified[c] if classified[c] else 0,
                "recall": tp[c]/actual[c] if actual[c] else 0,
                "f1": 2*tp[c]/(actual[c]+classified[c]) if actual[c]+classified[c] else 0}
            for c in pilot.CODES}


def measure(data_root, model_root, receipt):
    raw_train, train_rows = train.read_public_train(data_root)
    train_groups = {i: pilot.CODES_BY_TOPIC[label] for i, label in raw_train.items()}
    dev_groups, dev_rows = base.read_dev(data_root)
    if len(train_groups) != TRAIN_GROUPS or set(train_groups) & set(dev_groups):
        raise ValueError("unexpected train/dev split")
    models = {l: fit(train_rows[l], train_groups) for l in pilot.audit.LANGUAGES}
    del raw_train, train_rows
    majority_codes = base.predict_dev(dev_groups, dev_rows, lambda l, t: models[l][0])
    nb_codes = base.predict_dev(dev_groups, dev_rows, lambda l, t: models[l][1](t))
    train_counts = dict(Counter(train_groups.values()))
    archive = json.loads(LOCK.read_bytes())

    def summarize(groups, qwen_codes):
        qwen_scores = base.score_codes(groups, qwen_codes)
        if groups != dev_groups or qwen_scores != archive["scores"]:
            raise ValueError("archived unchanged dev scores changed")
        arms = {"unchanged_qwen": qwen_codes, "majority": majority_codes, "character_nb": nb_codes}
        scores = {name: {
            lang: {**pilot.metrics(groups, codes, sorted(groups)),
                   "classes": class_metrics(groups, codes)}
            for lang, codes in arm.items()} for name, arm in arms.items()}
        receipt.update(reproduced_qwen_baseline_scores=True, train_groups=len(train_groups),
                       train_label_counts=train_counts, dev_groups=len(groups),
                       train_vocab={lang: m[2] for lang, m in models.items()},
                       diagnostic_scores=scores)
        contrasts = {name: pilot.paired_scores(groups, qwen_codes, arm)
                     for name, arm in arms.items() if name != "unchanged_qwen"}
        for output in contrasts.values():
            # The frozen model-pilot signal is not a gate for these diagnostic comparators.
            output.pop("research_signal_threshold_met")
        receipt["diagnostic_contrasts"] = contrasts
        return qwen_scores

    receipt.update(phase="train_comparators", recipe_sha256=pilot.audit.sha(RECIPE.read_bytes()),
                   original_scores_receipt_sha256=pilot.audit.sha(LOCK.read_bytes()))
    base.measure(data_root, model_root, receipt, summarize=summarize)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "model_root", "receipt"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    receipt = {"schema_version": 1, "run_kind": "train_only_sib200_comparators",
               "status": "failed", "phase": "preconditions", "split": "dev",
               "qwen_fitted": False, "test_evaluated": False, "data_payload_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.data_root, args.model_root, receipt)
        except Exception as error:
            receipt["error_details"] = base.ref.guards.exception_details(error)
        finally:
            json.dump(receipt, destination, indent=2, allow_nan=False)
            destination.write("\n")
    return 0 if receipt["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
