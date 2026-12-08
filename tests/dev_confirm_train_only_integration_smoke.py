"""Pinned integration smoke: real public-train-only NB + Qwen, no external cohort."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import run_dev_confirm_cohort as runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    args = parser.parse_args()
    if any(os.environ.get(key) != "1" for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")):
        parser.exit(2, "model hub must be in offline mode\n")
    nb = runner.fit_train_only(args.data_root)
    classify, after = runner.load_models(args.model_root)
    row = {"group": "smoke", "source_cluster": "0"*64, "label": runner.paired.TOPICS[0],
           "translations": {runner.candidate.EN: "A copper clock ticks in an empty pantry.",
                            runner.candidate.HU: "Egy rézóra ketyeg az üres kamrában."}}
    predicted = runner.predict_rows([row], classify, nb)
    parsed = runner.paired.parse(json.dumps({"schema_version": 1, "groups": predicted}).encode())
    arms = predicted[0]["predictions"]
    if arms["candidate"][runner.candidate.EN] != arms["unchanged_qwen"][runner.candidate.EN]:
        raise ValueError("test English prediction drift")
    if runner.paired.score(parsed)["status"] != "inconclusive_insufficient_class_support":
        raise ValueError("one invented group must never qualify as an evaluation")
    after()
    print("PASS exact CPU parity, real train-only NB, shared English, one synthetic group not eligible")


if __name__ == "__main__":
    main()
