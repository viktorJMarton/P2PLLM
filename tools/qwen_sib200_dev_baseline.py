"""Measure unchanged pinned Qwen on SIB-200 dev only. Never read test data."""

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import qwen_linux_reference as linux, quality_reference as ref, sib200_pilot as pilot

WORK_DEV_GROUPS = 99
DEV_IDS_SHA = "d8f5a307e84262994ff53e52f2feb8f7faca1de8645b89a89a104410134c7387"
SPEC = ROOT / "work/WORK-0006-private-shared-learning/sib200-public-pilot.md"


def read_dev(data_root):
    rows_by_lang = {}
    groups = None
    for lang in pilot.audit.LANGUAGES:
        raw = (data_root / lang / "dev.tsv").read_bytes()
        if pilot.audit.sha(raw) != pilot.audit.FILE_DIGESTS[lang, "dev"]:
            raise ValueError("unexpected dev file digest")
        labels = pilot.audit.read_labels(raw)
        census = pilot.audit.summarize(labels)
        if census["groups"] != WORK_DEV_GROUPS or census["id_sha256"] != DEV_IDS_SHA:
            raise ValueError("unexpected dev group identity")
        if groups is None:
            groups = {i: pilot.CODES_BY_TOPIC[label] for i, label in labels.items()}
        elif groups != {i: pilot.CODES_BY_TOPIC[label] for i, label in labels.items()}:
            raise ValueError("unpaired bilingual groups")
        rows = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), delimiter="\t")
        rows_by_lang[lang] = {int(row["index_id"]): row["text"] for row in rows}
    return groups, rows_by_lang


def predict_dev(groups, rows, predict):
    indices = sorted(groups)
    predictions = {}
    for lang in pilot.audit.LANGUAGES:
        if set(rows[lang]) != set(groups):
            raise ValueError("bilingual dev group missing")
        codes = {i: predict(lang, rows[lang][i]) for i in indices}
        if not set(codes.values()) <= set(pilot.CODES):
            raise ValueError("unexpected classification code")
        predictions[lang] = codes
    return predictions


def score_codes(groups, predictions):
    indices = sorted(groups)
    return {lang: {**pilot.metrics(groups, codes, indices),
                   "correct": sum(codes[i] == groups[i] for i in indices),
                   "rows": len(codes),
                   "classified_codes_sha256": hashlib.sha256(
                       "".join(codes[i] for i in indices).encode("ascii")).hexdigest()}
            for lang, codes in predictions.items()}


def score_dev(groups, rows, predict):
    return score_codes(groups, predict_dev(groups, rows, predict))


def measure(data_root, model_root, receipt, *, summarize=score_codes):
    import resource

    groups, rows = read_dev(data_root)
    torch, model = linux.load_pinned_cpu(model_root, 0, 4, False, receipt)
    receipt["phase"] = "tokenizer"
    encode, tokens, provenance = pilot.pinned_encoding(model_root)
    receipt.update(**provenance, phase="forward",
                   protocol_sha256=hashlib.sha256(SPEC.read_bytes()).hexdigest(),
                   dataset_revision=pilot.audit.REVISION, group_ids_sha256=DEV_IDS_SHA,
                   groups=len(groups), output_mode="restricted_next_token_argmax")
    target_ids = [tokens[c] for c in pilot.CODES]

    def predict(lang, text):
        prefix = pilot.validated_input(encode, pilot.render(lang, text), tokens)
        inputs = torch.tensor([prefix], dtype=torch.long, device="cpu")
        result = model(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                       use_cache=False, logits_to_keep=1, return_dict=True)
        return pilot.choose_code(result.logits[0, -1, target_ids].tolist())

    started = time.monotonic()
    with torch.inference_mode():
        scores = summarize(groups, predict_dev(groups, rows, predict))
    elapsed = time.monotonic() - started
    if ref.model_state_fingerprint(model) != receipt["model_state"]:
        raise ref.CheckError("immutable_base_reference_changed")
    receipt.update(phase="complete", status="observed", scores=scores,
                   dev_scoring_seconds=round(elapsed, 3),
                   process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   frozen_model_state_unchanged=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path, help="new local file for scalar results")
    args = parser.parse_args()
    receipt = {"schema_version": 1, "run_kind": "unchanged_qwen_bilingual_sib200_dev",
               "status": "failed", "phase": "preconditions", "split": "dev",
               "training_run": False, "test_evaluated": False, "data_payload_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.data_root, args.model_root, receipt)
        except Exception as error:
            receipt["error_details"] = ref.guards.exception_details(error)
        finally:
            json.dump(receipt, destination, indent=2)
            destination.write("\n")
    return 0 if receipt["status"] == "observed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
