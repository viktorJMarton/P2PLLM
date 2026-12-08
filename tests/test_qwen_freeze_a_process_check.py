from copy import deepcopy
import unittest

from tools import qwen_freeze_a_process_check as process


class FreezeAProcessTests(unittest.TestCase):
    def records(self):
        receipts = []
        for role in process.ROLES:
            receipt = dict(role=role, status="observed", frozen_base_unchanged=True,
                           recipe_sha256=process.multi.RECIPE_SHA256,
                           dataset_revision=process.pilot.audit.REVISION,
                           model_revision=process.ref.MODEL_REVISION,
                           checkpoint_sha256="b"*64, model_state={"sha256": "c"*64},
                           lock_sha256="d"*64, tokenizer_sha256="e"*64, label_token_ids_sha256="f"*64,
                           frozen_a_sha256=process.one.A_SHA256, initial_b_sha256=process.one.B0_SHA256,
                           cpu_threads=4, deterministic_algorithms=True, shards={})
            for index in process.selected_shards(role):
                receipt["shards"][str(index)] = dict(
                    b_digest=str(index)*64, groups_digest=process.SHARD_DIGESTS[index],
                    target_exposures=28, unique_rows=14)
            if role == "reference":
                receipt["merged_b_sha256"] = process.HISTORICAL_MERGE
            receipts.append(receipt)
        return receipts

    def test_requires_named_disjoint_workers_and_reference(self):
        self.assertEqual([process.selected_shards(role) for role in process.ROLES], [(0,), (1,), (0, 1)])
        with self.assertRaises(ValueError):
            process.selected_shards("any")
        records = self.records()
        result = process.validate_workers(*records)
        self.assertTrue(result["worker_update_hashes_match"])
        self.assertFalse(result["worker_updates_transferred"])
        self.assertFalse(result["device_or_privacy_evidence"])
        with self.assertRaises(ValueError):
            process.validate_workers(records[1], records[0], records[2])

    def test_rejects_mismatched_hash_budget_and_missing_worker(self):
        for key, bad in [("b_digest", "1"*64), ("target_exposures", 27),
                         ("groups_digest", process.SHARD_DIGESTS[1])]:
            entries = deepcopy(self.records())
            entries[0]["shards"]["0"][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                process.validate_workers(*entries)
        entries = self.records()
        entries[1]["status"] = "failed"
        with self.assertRaises(ValueError):
            process.validate_workers(*entries)

    def test_rejects_model_or_historical_merge_drift(self):
        for idx, key, bad in [(0, "tokenizer_sha256", "9"*64), (2, "merged_b_sha256", "9"*64),
                              (1, "cpu_threads", 1)]:
            entries = self.records()
            entries[idx][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                process.validate_workers(*entries)
