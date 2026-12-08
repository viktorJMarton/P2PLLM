#!/usr/bin/env python3
"""Check bounded blind-review metadata for the exact proposed paired cohort."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import audit_dev_confirm_isolation as cohort
from tools import score_dev_confirm_paired as paired

REVIEWERS = ("reviewer_1", "reviewer_2")
ATTESTATIONS = ("equivalent", "translation_mismatch", "unresolved")


def validate(candidate_raw, review_raw):
    checked = cohort.read_candidate(candidate_raw)
    if len({cluster for cluster, _ in checked}) != len(checked):
        raise ValueError("the candidate has repeated origin clusters")
    candidate = json.loads(candidate_raw, object_pairs_hook=cohort.unique_object)
    review = json.loads(review_raw, object_pairs_hook=cohort.unique_object)
    if (not isinstance(review, dict) or set(review) != {"schema_version", "candidate_sha256", "groups"}
            or type(review["schema_version"]) is not int or review["schema_version"] != 1
            or review["candidate_sha256"] != cohort.sha(candidate_raw) or not isinstance(review["groups"], list)
            or len(review["groups"]) != len(candidate)):
        raise ValueError("review snapshot does not match the candidate")
    by_group = {row["group"]: row for row in candidate}
    seen, counts, excluded = set(), Counter(), Counter()
    for review_row in review["groups"]:
        if not isinstance(review_row, dict) or set(review_row) != {"group", "votes", "origin_review"}:
            raise ValueError("invalid review row")
        key = review_row["group"]
        if not isinstance(key, str) or key not in by_group or key in seen:
            raise ValueError("invalid or duplicate review group")
        seen.add(key)
        origin = review_row["origin_review"]
        if origin not in ("verified", "unresolved"):
            raise ValueError("invalid origin status")
        votes = review_row["votes"]
        if not isinstance(votes, dict) or set(votes) != set(REVIEWERS):
            raise ValueError("exactly two reviewer slots are required")
        votes_by_language, verdicts = [], []
        for slot in REVIEWERS:
            vote = votes[slot]
            if (not isinstance(vote, dict) or set(vote) != {"labels", "translation"}
                    or vote["translation"] not in ATTESTATIONS or not isinstance(vote["labels"], dict)
                    or set(vote["labels"]) != set(paired.LANGUAGES)):
                raise ValueError("invalid blind review vote")
            for lang in paired.LANGUAGES:
                label = vote["labels"][lang]
                if not isinstance(label, str) or label not in (*paired.TOPICS, "ambiguous"):
                    raise ValueError("invalid blind label")
                votes_by_language.append(label)
            verdicts.append(vote["translation"])
        # Stable priority gives each rejected pair exactly one aggregate reason.
        if origin != "verified":
            excluded["origin_unverified"] += 1
        elif verdicts != ["equivalent"] * 2:
            excluded["translation_mismatch_or_unresolved"] += 1
        elif "ambiguous" in votes_by_language or len(set(votes_by_language)) != 1:
            excluded["ambiguous_or_disagreement"] += 1
        elif votes_by_language[0] != by_group[key]["label"]:
            excluded["proposed_label_disagrees"] += 1
        else:
            counts[votes_by_language[0]] += 1
    support = all(counts[label] >= paired.MIN_PER_TOPIC for label in paired.TOPICS)
    status = ("insufficient_reviewed_support" if not support else
              "exclusions_need_final_freeze" if excluded else "review_metadata_consistent")
    return {"schema_version": 1, "status": status, "candidate_sha256": cohort.sha(candidate_raw),
            "review_sha256": cohort.sha(review_raw),
            "reviewed_topic_counts": {label: counts[label] for label in paired.TOPICS},
            "exclusion_counts": dict(sorted(excluded.items())), "minimum_per_topic": paired.MIN_PER_TOPIC,
            "human_review_or_rights_attested_by_tool": False, "model_scored": False, "locked_test_read": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--candidate-sha256", required=True)
    parser.add_argument("--review-sha256", required=True)
    args = parser.parse_args()
    try:
        if (args.candidate.suffix != ".json" or args.review.suffix != ".json" or
                args.candidate_sha256 in cohort.sib.FILE_DIGESTS.values() or
                args.review_sha256 in cohort.sib.FILE_DIGESTS.values()):
            raise ValueError("two separate, pinned JSON inputs are required")
        candidate = cohort.read_pinned(args.candidate, args.candidate_sha256)
        review = cohort.read_pinned(args.review, args.review_sha256)
        result = validate(candidate, review)
    except (OSError, ValueError, UnicodeError, RecursionError):
        parser.exit(2, "Bilingual review metadata rejected.\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "review_metadata_consistent" else 1


if __name__ == "__main__":
    raise SystemExit(main())
