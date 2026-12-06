# WORK-0006: Separate letter, topic, and menu-position stability

Exploratory plan frozen before running the four prompt arms; prior v1 dev
outcomes were known. The full fixed 99 development groups per language
are scored on the pinned unchanged Qwen model. Do not fit, read train or
final test, or change the prior protocol. The 2×2 arms: original, rotate
each topic's answer letter +1 mod 7 in fixed topic order, move the first
two menu entries to the end keeping topic–letter pairs intact, combine
the two. Every arm retains the same label-token set, prefix framing,
input text, one-step restricted argmax, and alphabetical tie-breaker.
The original arm must reproduce both frozen dev score digests.

For each arm report histograms in emitted-letter, decoded-topic and
one-based menu-position space. Report exact paired agreement with the
original and between one-factor neighbors using all three identities.
Use the frozen paired group bootstrap for descriptive macro-F1 changes,
not the adapter improvement threshold. Compare observed patterns with
literal, position and topic invariance predictions. Rank/topic are
identical by construction for mapping-only, and letter/topic for
order-only. The factorial pattern can disambiguate some outcomes but
one remapping/rotation does not fully identify mechanism. No per-group
data, logits, fitted weights, Android run or product claims.
