import copy
import unittest

from tools import check_noise_pair_evidence as check


def fixture():
    trials = [
        {"trial": name, "fresh_session": True, "listener_ready": True, "pair_input_observed": True,
         "client_outcome": "square_49", "server_outcome": "served", "client_exit": 0, "server_exit": 0}
        for name in check.TRIALS
    ]
    trials[1].update(client_outcome="closed_without_result", server_outcome="explicit_unlisted_identity_denial",
                     client_exit=1, server_exit=124)
    return {
        "schema_version": 1, "source": "synthetic_fixture", "lab_revision": check.plan.LAB_REVISION,
        "android_sha256": check.plan.ANDROID_SHA, "linux_sha256": check.LINUX_SHA,
        "device_class": "fixture", "android_abi": "arm64-v8a", "android_api": 34,
        "pairing_scope": {"authorized_same_physical_pair": True, "same_selected_lan_and_port": True,
                          "trusted_out_of_band_ids": True, "local_cleanup_complete": True},
        "trials": trials,
    }


class NoisePairEvidenceTests(unittest.TestCase):
    def test_completed_fixture_is_not_device_attestation(self):
        outcome = check.observe(fixture())
        self.assertEqual(outcome["outcome"], "reported_conditions_match")
        self.assertTrue(outcome["fixture"])
        self.assertFalse(outcome["device_attested"])
        self.assertFalse(outcome["device_runs_by_tool"])

    def test_timeout_unreachable_and_no_handler_alone_are_inconclusive(self):
        for state in ("timeout", "listen_failed", "no_handler_result"):
            env = fixture()
            env["trials"][1].update(client_outcome="timeout", server_outcome=state)
            self.assertEqual(check.observe(env)["outcome"], "inconclusive_negative_cause")

    def test_scope_and_both_bookends_required(self):
        base = fixture()
        tests = [
            ("pairing_scope", "same_selected_lan_and_port", False),
            (0, "listener_ready", False), (2, "server_exit", 1), (1, "fresh_session", False),
        ]
        for index, key, value in tests:
            with self.subTest(key=key):
                env = copy.deepcopy(base)
                target = env[index] if isinstance(index, str) else env["trials"][index]
                target[key] = value
                self.assertEqual(check.observe(env)["outcome"], "inconclusive_scope_or_bracketing")

    def test_negative_success_is_never_a_denial(self):
        env = fixture()
        env["trials"][1].update(client_outcome="square_49")
        self.assertEqual(check.observe(env)["outcome"], "negative_result_unexpectedly_observed")

    def test_rejects_raw_data_or_ambiguous_types(self):
        for change in ({"ipv4": "192.168.53.20"}, {"linux_sha256": "0"*64},
                       {"android_api": True}, {"device_class": "Galaxy_A72"}):
            with self.subTest(fields=tuple(change)), self.assertRaises(ValueError):
                check.observe(fixture() | change)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            check.unique_object([("source","synthetic_fixture"),("source","operator_observation")])


if __name__ == "__main__":
    unittest.main()
