"""Opt-in pinned CPU smoke, using one invented bilingual input, not a cohort."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import dev_confirm_prompt_candidate as candidate
from tools import sib200_text_control as prior


def run(model_root):
    sem = candidate.sem
    raw = prior.REFERENCE.read_bytes()
    if sem.pilot.audit.sha(raw) != prior.REFERENCE_SHA:
        raise ValueError("cold reference changed")
    reference = json.loads(raw)
    report = {}
    torch, model = sem.base.linux.load_pinned_cpu(model_root, 0, 4, False, report)
    encode, _, provenance = sem.pilot.pinned_encoding(model_root)
    report.update(provenance)
    keys = ("checkpoint_sha256", "tokenizer_sha256", "lock_sha256", "model_state",
            "model_revision", "python", "packages", "dtype", "cpu_threads", "platform")
    if any(report[k] != reference[k] for k in keys):
        raise ValueError("pinned runtime or state changed")
    qwen = candidate.prepare_qwen(torch, model, encode)

    def placeholder_nb(_text):
        return sem.pilot.CODES[0]

    example = {candidate.EN: "A brass clock ticks twice in an empty room.",
               candidate.HU: "Egy rézóra kétszer ketyeg egy üres szobában."}
    nb = {candidate.EN: placeholder_nb, candidate.HU: placeholder_nb}
    observed = candidate.predict_paired_group(example, qwen, nb)
    if observed["candidate"][candidate.EN] != observed["unchanged_qwen"][candidate.EN]:
        raise ValueError("English prediction was not shared")
    if sem.base.ref.model_state_fingerprint(model) != reference["model_state"]:
        raise ValueError("model state changed during smoke")
    print("PASS pinned CPU routing and parity; EN shared; NB stub; no cohort or model change")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_root", type=Path)
    run(parser.parse_args().model_root)
