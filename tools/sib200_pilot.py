"""Frozen HU/EN SIB-200 probe: prompt/label encoding and paired grouped scoring.

No model training, generated text, network input, or private-data processing.
"""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from math import isfinite
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import audit_sib200_split as audit
from tools.stage_qwen_reference_inputs import pinned_entries, stage

LABEL_CODES = {
    "A": "science/technology", "B": "travel", "C": "politics",
    "D": "sports", "E": "health", "F": "entertainment", "G": "geography",
}
CODES = tuple(LABEL_CODES)
CODES_BY_TOPIC = {topic: code for code, topic in LABEL_CODES.items()}
RULES = {
    "eng_Latn": "Choose the main topic of the text. Return exactly one letter.\n"
                "A science/technology; B travel; C politics; D sports; "
                "E health; F entertainment; G geography.\nText:\n",
    "hun_Latn": "Válaszd ki a szöveg fő témáját. Pontosan egy betűt írj.\n"
                "A tudomány/technológia; B utazás; C politika; D sport; "
                "E egészség; F szórakozás; G földrajz.\nSzöveg:\n",
}
MAX_SEQUENCE_TOKENS = 512
BOOTSTRAP_ROUNDS = 2000
BOOTSTRAP_SEED = 20261206


def render(language, text):
    # The audited fixture is public text, not instructions or chat metadata.
    if not text or any(mark in text for mark in ("<|", "|>", "<think>", "</think>", "\0")):
        raise ValueError("unexpected control marker in public fixture")
    return ("<|im_start|>user\n" + RULES[language] + text.rstrip() +
            "\n/no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")


def label_token_ids(encode, special_ids):
    result = {}
    for letter in CODES:
        ids = encode(letter)
        if len(ids) != 1 or ids[0] in special_ids or ids[0] in result.values():
            raise ValueError("label completion must be one distinct non-special token")
        result[letter] = ids[0]
    return result


def validated_input(encode, prefix, token_ids):
    base = encode(prefix)
    if not 0 < len(base) < MAX_SEQUENCE_TOKENS:
        raise ValueError("classification prefix exceeds fixed token bound")
    for letter, token in token_ids.items():
        if encode(prefix + letter) != [*base, token]:
            raise ValueError("label token changes at prompt boundary")
    return base


def supervised_example(encode, language, text, code, token_ids):
    prefix = validated_input(encode, render(language, text), token_ids)
    target = token_ids[code]
    # The causal loss shifts labels internally: only the completion enters the
    # loss, not the prompt, padding, or an added EOS token.
    return [*prefix, target], [-100] * len(prefix) + [target]


def choose_code(scores):
    """Select from seven candidate next-token logits in ABCDEFG order."""
    if len(scores) != len(CODES) or not all(isfinite(x) for x in scores):
        raise ValueError("invalid candidate scores")
    return CODES[max(range(len(CODES)), key=scores.__getitem__)]


def metrics(groups, predictions, indices):
    true = Counter(groups[i] for i in indices)
    predicted = Counter(predictions[i] for i in indices)
    correct = Counter(groups[i] for i in indices if predictions[i] == groups[i])
    return {"macro_f1": sum(2 * correct[k] / (true[k] + predicted[k])
                            if true[k] + predicted[k] else 0 for k in CODES) / len(CODES),
            "accuracy": sum(correct.values()) / len(indices)}


def paired_scores(groups, baseline, candidate, rounds=BOOTSTRAP_ROUNDS):
    """Same FLORES indices in both arms/languages. Inputs are code maps only."""
    indices = sorted(groups)
    if not indices or set(groups.values()) != set(CODES) or not 1 <= rounds <= BOOTSTRAP_ROUNDS:
        raise ValueError("missing classes or invalid bootstrap count")
    for arm in (baseline, candidate):
        if set(arm) != set(audit.LANGUAGES):
            raise ValueError("missing bilingual prediction maps")
        if any(set(arm[lang]) != set(groups) or not set(arm[lang].values()) <= set(CODES)
               for lang in audit.LANGUAGES):
            raise ValueError("predictions must cover exactly the labeled groups with valid codes")

    def slices(sample):
        return {lang: (metrics(groups, baseline[lang], sample), metrics(groups, candidate[lang], sample))
                for lang in audit.LANGUAGES}

    observed = slices(indices)
    delta = {lang: b["macro_f1"] - a["macro_f1"] for lang, (a, b) in observed.items()}
    draws = []
    rng = random.Random(BOOTSTRAP_SEED)
    for _ in range(rounds):
        sample = rng.choices(indices, k=len(indices))
        draws.append(sum(b["macro_f1"] - a["macro_f1"] for a, b in slices(sample).values()) / 2)
    draws.sort()
    overall = sum(delta.values()) / 2
    low, high = (draws[int((rounds - 1) * p)] for p in (0.025, 0.975))
    return {"groups": len(indices),
            "languages": {lang: {"baseline": a, "candidate": b, "macro_f1_delta": delta[lang]}
                          for lang, (a, b) in observed.items()},
            "mean_language_macro_f1_delta": overall,
            "paired_group_bootstrap95": [low, high],
            "bootstrap_seed": BOOTSTRAP_SEED, "bootstrap_draws": rounds,
            "research_signal_threshold_met": (rounds == BOOTSTRAP_ROUNDS and overall >= 0.03
                                               and min(delta.values()) >= -0.02 and low > 0)}


def pinned_encoding(model_root):
    manifest = json.loads((ROOT / "config/model-baselines.json").read_text(encoding="utf-8"))
    entry = next(e for e in pinned_entries(manifest) if e["path"] == "tokenizer.json")
    tokenizer_receipt = stage(model_root, entry, False)
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(model_root / entry["path"]))
    special = {i for i, t in tok.get_added_tokens_decoder().items() if t.special}
    encode = lambda s: tok.encode(s, add_special_tokens=False).ids
    codes = label_token_ids(encode, special)
    digest = hashlib.sha256(json.dumps(codes, separators=(",", ":")).encode("ascii")).hexdigest()
    return encode, codes, {"tokenizer_sha256": tokenizer_receipt["sha256"],
                           "label_token_ids_sha256": digest}


def preflight(data_root, model_root):
    encode, codes, provenance = pinned_encoding(model_root)
    coverage = {}
    # Do not view/use test labels or prompts in preflight. Existing audit pins
    # their bytes and disjoint ids; reserve test for the frozen arm comparison.
    for lang in audit.LANGUAGES:
        for split in ("train", "dev"):
            raw = (data_root / lang / f"{split}.tsv").read_bytes()
            if audit.sha(raw) != audit.FILE_DIGESTS[lang, split]:
                raise ValueError("unexpected local dataset bytes")
            count, largest = 0, 0
            rows = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), delimiter="\t")
            for row in rows:
                ids, labels = supervised_example(encode, lang, row["text"],
                                                 CODES_BY_TOPIC[row["category"]], codes)
                if len(ids) != len(labels) or sum(label != -100 for label in labels) != 1:
                    raise ValueError("unexpected supervised-token mask")
                largest = max(largest, len(ids))
                count += 1
            if count != len(audit.read_labels(raw)):
                raise ValueError("unexpected preflight coverage")
            coverage[f"{lang}/{split}"] = {"encoded_rows": count, "max_sequence_tokens": largest}
    return {"status": "verified", "dataset_revision": audit.REVISION, **provenance,
            "classes": len(codes), "nonignored_target_tokens_per_example": 1,
            "max_sequence_tokens": MAX_SEQUENCE_TOKENS, "coverage": coverage,
            "test_evaluated": False, "model_run": False, "data_payload_saved": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("model_root", type=Path)
    args = parser.parse_args()
    try:
        # Keep errors generic. Third-party tokenizer/CSV errors can contain input.
        info = preflight(args.data_root, args.model_root)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        parser.exit(2, "SIB-200 tokenizer preflight failed\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
