"""Offline dev-confirm orchestration; no cohort selection or production CLI.

A separately reviewed and fingerprint-bound cohort is still required.
"""
from collections import Counter
import json
import os
from pathlib import Path

from tools import audit_dev_confirm_isolation as isolation
from tools import dev_confirm_prompt_candidate as candidate
from tools import score_dev_confirm_paired as paired
from tools import sib200_text_control as prior
from tools import sib200_train_baselines as comparator

BASE_FIELDS = ("checkpoint_sha256", "tokenizer_sha256", "lock_sha256", "model_state",
               "model_revision", "python", "packages", "dtype", "cpu_threads", "platform")


def load_models(model_root):
    sem = candidate.sem
    raw = prior.REFERENCE.read_bytes()
    if isolation.sha(raw) != prior.REFERENCE_SHA:
        raise ValueError("cold reference changed")
    reference = json.loads(raw)
    report = {}
    torch, model = sem.base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, _, provenance = sem.pilot.pinned_encoding(model_root)
    report.update(provenance)
    if {key: report[key] for key in BASE_FIELDS} != {key: reference[key] for key in BASE_FIELDS}:
        raise ValueError("pinned runtime or state changed")
    classify = candidate.prepare_qwen(torch, model, encode)

    def verify_after():
        if model.training or sem.base.ref.model_state_fingerprint(model) != reference["model_state"]:
            raise ValueError("model state changed during confirmation")

    return classify, verify_after


def fit_train_only(data_root):
    for lang in paired.LANGUAGES:
        train = data_root / lang / "train.tsv"
        if train.resolve() != data_root.resolve() / lang / "train.tsv":
            raise ValueError("redirected training path")
    labels, texts = comparator.train.read_public_train(data_root)
    if len(labels) != comparator.TRAIN_GROUPS:
        raise ValueError("unexpected training population")
    codes = {index: candidate.sem.pilot.CODES_BY_TOPIC[label] for index, label in labels.items()}
    return {lang: comparator.fit(texts[lang], codes)[1] for lang in paired.LANGUAGES}


def verified_candidates(path, pin, data_root):
    if path.resolve().suffix != ".json" or pin in isolation.sib.FILE_DIGESTS.values():
        raise ValueError("a separate candidate JSON is required")
    raw = isolation.read_pinned(path, pin)
    checked = isolation.read_candidate(raw)
    rows = json.loads(raw, object_pairs_hook=isolation.unique_object)
    counts = Counter(row["label"] for row in rows)
    if any(counts[label] < paired.MIN_PER_TOPIC for label in paired.TOPICS):
        raise ValueError("insufficient fixed class support")
    if any(isolation.screen(checked, isolation.read_reference(data_root)).values()):
        raise ValueError("source or text overlap detected")
    return sorted(rows, key=lambda row: row["group"])


def predict_rows(rows, classify, nb):
    # Per-group predictions are held only in memory for the aggregate scorer.
    results = []
    code_to_topic = candidate.sem.pilot.LABEL_CODES
    for row in rows:
        arms = candidate.predict_paired_group(row["translations"], classify, nb)
        results.append({
            "group": row["group"], "source_cluster": row["source_cluster"], "label": row["label"],
            "predictions": {arm: {lang: code_to_topic[code] for lang, code in pair.items()}
                            for arm, pair in arms.items()},
        })
    return results


def measure(candidate_path: Path, candidate_sha: str, data_root: Path, model_root: Path):
    """Produce aggregate-only scores; do not call without separate source approval."""
    if any(os.environ.get(key) != "1" for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")):
        raise ValueError("model hub must be in offline mode")
    rows = verified_candidates(candidate_path, candidate_sha, data_root)
    train_only_nb = fit_train_only(data_root)
    classify, verify_after = load_models(model_root)
    predicted = predict_rows(rows, classify, train_only_nb)
    if any(row["predictions"]["candidate"][candidate.EN] !=
           row["predictions"]["unchanged_qwen"][candidate.EN] for row in predicted):
        raise ValueError("English prediction drift")
    score_rows = paired.parse(json.dumps({"schema_version": 1, "groups": predicted}).encode())
    verify_after()
    return paired.score(score_rows) | {"model_run_by_tool": True, "recipe_id": candidate.RECIPE_ID,
        "candidate_sha256": candidate_sha, "train_groups_per_language": comparator.TRAIN_GROUPS,
        "unchanged_english_reused": True, "locked_reference_test_read": False,
        "source_approval_performed": False, "held_out_product_acceptance": False}
