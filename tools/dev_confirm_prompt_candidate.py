"""Frozen WORK-0006 dev-confirm prompt routing; no dataset or scoring CLI."""

from tools import sib200_semantic_continuations as sem

EN = "eng_Latn"
HU = "hun_Latn"
RECIPE_ID = "dev-confirm-whole-english-block-v1"


def predict_paired_group(texts, classify, train_only_nb):
    """Classify one existing paired group; the EN Qwen prediction is shared."""
    if set(texts) != {EN, HU} or set(train_only_nb) != {EN, HU}:
        raise ValueError("two aligned languages and two train-only comparators required")
    if any(not isinstance(text, str) or not text.strip() for text in texts.values()):
        raise ValueError("both paired inputs require nonempty text")
    if not callable(classify) or any(not callable(predict) for predict in train_only_nb.values()):
        raise ValueError("missing frozen classifier")
    common_en = classify(EN, texts[EN])
    predictions = {
        "unchanged_qwen": {EN: common_en, HU: classify(HU, texts[HU])},
        "candidate": {EN: common_en, HU: classify(EN, texts[HU])},
        "train_only_nb": {language: train_only_nb[language](texts[language]) for language in (EN, HU)},
    }
    if any(code not in sem.pilot.CODES for arm in predictions.values() for code in arm.values()):
        raise ValueError("classifier returned an unknown class")
    return predictions


def prepare_qwen(torch, model, encode):
    """Reuse the diagnostic's whole block and neutral-adjusted scoring.

    Require per-call score and winning-label parity for a future cohort.
    The runner must verify the pinned model fingerprint before and after
    the full run. Each real input is checked, not silently retried.
    """
    if model.training:
        raise ValueError("confirmation scorer requires evaluation mode")

    def encode_block(language, text):
        prefix, labels = sem.prompt(language, text)
        return sem.continuations(encode, prefix, labels)

    def checked_scores(ids, tails):
        fast = sem.cached_scores(torch, model, ids, tails)
        serial = sem.uncached_scores(torch, model, ids, tails)
        reversed_cache = sem.cached_scores(torch, model, ids, tails[::-1])[::-1]
        sem.compare_scores(fast, serial)
        sem.compare_scores(fast, reversed_cache)
        return fast, serial, reversed_cache

    neutral = {}
    with torch.inference_mode():
        for block in (EN, HU):
            ids, tails = encode_block(block, sem.NEUTRAL)
            neutral[block] = (checked_scores(ids, tails), list(map(len, tails)))

    def classify(block, text):
        priors, expected_lengths = neutral[block]
        ids, tails = encode_block(block, text)
        lengths = list(map(len, tails))
        if lengths != expected_lengths:
            raise ValueError("candidate lengths changed from neutral")
        with torch.inference_mode():
            scores = checked_scores(ids, tails)
        winners = [sem.choose(values, lengths, prior)["neutral_adjusted"]
                   for values, prior in zip(scores, priors, strict=True)]
        if len(set(winners)) != 1:
            raise ValueError("neutral-adjusted decision depends on scoring path")
        return winners[0]

    return classify
