from copy import deepcopy
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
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

    def test_pipe_rejects_missing_partial_or_replaced_bytes_before_tensor_load(self):
        class NoTorch:
            def __getattribute__(self, _name):
                raise AssertionError("Unexpected tensor load")

        for frames in ([], [b""], [b"", b""],
                       [b"A" * process.UPDATE_BYTES, b"B" * process.UPDATE_BYTES],
                       [b"A" * (process.UPDATE_BYTES + 1), b""]):
            first, second, reference = self.records()
            with self.subTest(lengths=list(map(len, frames))), self.assertRaises(ValueError):
                process.merge_worker_bytes((first, second), reference, frames, NoTorch())

    def test_first_frame_hash_is_bound_to_named_worker_not_only_length(self):
        frames = [b"a" * process.UPDATE_BYTES, b"b" * process.UPDATE_BYTES]
        first, second, reference = self.records()
        for index, record in enumerate((first, second)):
            value = hashlib.sha256(frames[index]).hexdigest()
            record["shards"][str(index)]["b_digest"] = value
            reference["shards"][str(index)]["b_digest"] = value
        with self.assertRaisesRegex(ValueError, "length or digest"):
            process.merge_worker_bytes((first, second), reference, frames[::-1], None)

    def test_worker_refuses_to_write_adapter_to_a_regular_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = root / "report.json"
            output = root / "output"
            with output.open("wb") as stream:
                result = subprocess.run(
                    [sys.executable, process.__file__, "fit", "missing", "missing", str(report),
                     "--role", "worker-1", "--public-update-pipe"],
                    stdout=stream, stderr=subprocess.PIPE, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(report.exists())
            self.assertEqual(output.stat().st_size, 0)
