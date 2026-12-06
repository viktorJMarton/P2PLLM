"""Fixed-witness provenance gates for the local donor exchange."""

import copy
import unittest
from unittest.mock import patch

from tools import qwen_r_attention_kv_exchange as probe


class OperandWitnessTests(unittest.TestCase):
    def test_published_receipts_bind_both_exact_artifacts(self):
        for mode in probe.MODES:
            with self.subTest(mode=mode):
                p = probe.witness.pinned(mode)
                self.assertEqual(p["all_executed_packs_unchanged"], 196)
                probe.witness.check_pins(p, p["pte"], p["ptd"])

    def test_changed_sidecar_fails_even_with_same_graph(self):
        p = probe.witness.pinned("cached")
        changed = copy.deepcopy(p["ptd"])
        changed["b"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(probe.base.host.ProbeError, "native_operand_artifact_commitments_changed"):
            probe.witness.check_pins(p, p["pte"], changed)

    def test_same_size_changed_graph_fails(self):
        p = probe.witness.pinned("uncached")
        changed = dict(p["pte"], sha256="0" * 64)
        with self.assertRaisesRegex(probe.base.host.ProbeError, "native_operand_artifact_commitments_changed"):
            probe.witness.check_pins(p, changed, p["ptd"])

    def test_failed_prior_receipt_cannot_supply_native_trace(self):
        p = dict(probe.witness.pinned("cached"), status="failed")
        with patch.object(probe.witness.json, "loads", return_value=p):
            with self.assertRaisesRegex(probe.base.host.ProbeError, "unverified_operand_artifact"):
                probe.witness.pinned("cached")
