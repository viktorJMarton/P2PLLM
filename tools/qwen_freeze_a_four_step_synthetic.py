"""One fixed synthetic Qwen four-step drift diagnostic; no external dataset."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import qwen_freeze_a_two_step as two

v1 = two.v1
RECIPE = "5e781d149dc567fc0a37d664be4e0c48b6af2d1e34e110998c2955876e5fc2ed"
FIXTURE = "9424b686de0c82d93ec04cf7eae7e236476c0108e3fd99ed17fb2e302de0710e"


def read_exact(name, digest):
    raw = (v1.WORK / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise v1.ref.CheckError("experiment_recipe_or_fixture_changed")
    return raw


def measure(model_root, receipt):
    for name, digest in (("qwen-one-step-control.md", v1.RECIPE_SHA256),
                         ("qwen-padded-one-step-control.md", two.padded.RECIPE_SHA256),
                         ("qwen-two-step-control.md", two.RECIPE_SHA256),
                         ("qwen-four-step-synthetic-control.md", RECIPE)):
        read_exact(name, digest)
    fixture = json.loads(read_exact("qwen-four-step-synthetic-fixture.json", FIXTURE))
    if [len(shard) for shard in fixture] != [2, 3]:
        raise v1.ref.CheckError("unexpected_synthetic_shard_shape")
    torch, model = v1.linux.load_pinned_cpu(model_root, 0, 4, True, receipt)
    encode, token_ids, provenance = v1.pilot.pinned_encoding(model_root)
    shards = []
    for worker, shard in enumerate(fixture):
        encoded = []
        for i, (code, hu, en) in enumerate(shard):
            group = worker * 3 + i
            texts = {"eng_Latn": en, "hun_Latn": hu}
            for lang in v1.pilot.audit.LANGUAGES:
                ids, labels = v1.pilot.supervised_example(encode, lang, texts[lang], code, token_ids)
                if len(ids) != len(labels) or labels != [-100] * (len(ids) - 1) + [ids[-1]]:
                    raise v1.ref.CheckError("unexpected_synthetic_supervision")
                encoded.append((group, lang, ids[:-1], labels[-1]))
        shards.append(encoded)
    receipt.update(phase="four_step", **provenance, recipe_sha256=RECIPE, fixture_sha256=FIXTURE,
                   external_cohort_opened=False, synthetic_groups=[2, 3], steps=4)
    two.run_control(torch, model, shards, receipt, steps=4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_root", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    receipt = {"schema_version": 1, "run_kind": "synthetic-qwen-four-step", "status": "failed",
               "phase": "preconditions", "split": "synthetic_train_only", "dev_or_test_scored": False,
               "network_exercised": False, "data_payload_saved": False, "weights_saved": False}
    with args.receipt.open("x", encoding="utf-8") as destination:
        with open(os.devnull, "w", encoding="utf-8") as null:
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
        try:
            measure(args.model_root, receipt)
        except Exception as error:
            receipt["error_details"] = v1.ref.guards.exception_details(error)
        finally:
            json.dump(receipt, destination, indent=2)
            destination.write("\n")
    return {"observed": 0, "failed": 1, "inconclusive": 3}[receipt["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
