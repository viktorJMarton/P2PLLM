import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_android_offline_ui_smoke import complete
from test_check_noise_pair_evidence import fixture
from tools import check_android_acceptance_lanes as lanes


def reported_lan():
    plan = lanes.pair.plan
    return fixture() | {"schema_version": 2, "lab_revision": plan.V2_LAB_REVISION,
                        "android_sha256": plan.V2_ANDROID_SHA, "linux_sha256": plan.V2_LINUX_SHA,
                        "source": "operator_observation", "device_class": "Galaxy_A72"}


class AcceptanceLanesTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def store(self, name, obj):
        path = self.root / name
        path.write_text(json.dumps(obj))
        return path

    def test_offline_alone_does_not_promote_lan(self):
        summary, code = lanes.summarize(self.store("offline.json", complete()))
        self.assertEqual((summary["offline_app"], summary["standalone_lan_lab"], code),
                         ("operator_reported_pass", "not_provided", 3))

    def test_lan_alone_does_not_promote_app(self):
        summary, code = lanes.summarize(lan_path=self.store("lan.json", reported_lan()))
        self.assertEqual((summary["offline_app"], summary["standalone_lan_lab"], code),
                         ("not_provided", "operator_reported_match", 3))

    def test_legacy_and_v2_fixture_cannot_promote(self):
        app = self.store("offline.json", complete())
        synthetic = reported_lan() | {"source": "synthetic_fixture", "device_class": "fixture"}
        legacy = fixture() | {"source": "operator_observation", "device_class": "Galaxy_A72"}
        for obj, expected in ((synthetic, "synthetic_fixture_only"),
                              (legacy, "inconclusive_legacy_denial_unavailable")):
            summary, code = lanes.summarize(app, self.store("lan.json", obj))
            self.assertEqual((summary["standalone_lan_lab"], summary["both_operator_reports_match"], code),
                             (expected, False, 3))

    def test_both_report_shapes_do_not_attest_anything(self):
        summary, code = lanes.summarize(self.store("offline.json", complete()),
                                        self.store("lan.json", reported_lan()))
        self.assertEqual(code, 0)
        self.assertTrue(summary["both_operator_reports_match"])
        for key in ("device_attested", "app_network_integration_tested", "privacy_verified", "release_approved"):
            self.assertIs(summary[key], False)

    def test_bad_negative_stays_visible_when_app_report_matches(self):
        obj = reported_lan()
        obj["trials"][1].update(client_outcome="square_49")
        summary, code = lanes.summarize(self.store("offline.json", complete()), self.store("lan.json", obj))
        self.assertEqual((summary["standalone_lan_lab"], code), ("negative_result_unexpectedly_observed", 1))

    def test_swapped_documents_fail_closed(self):
        summary, code = lanes.summarize(self.store("a.json", reported_lan()), self.store("b.json", complete()))
        self.assertEqual((summary["offline_app"], summary["standalone_lan_lab"], code),
                         ("invalid_receipt", "invalid_receipt", 2))

    def test_cli_malformed_one_lane_does_not_echo_or_erase_other_lane(self):
        path = self.root / "bad.json"
        path.write_text('{"serial":"do-not-echo","serial":"duplicated"}')
        result = subprocess.run([sys.executable, lanes.__file__, "--offline-receipt",
                                 self.store("offline.json", complete()), "--lan-receipt", path],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("do-not-echo", result.stdout)
        self.assertEqual(json.loads(result.stdout)["offline_app"], "operator_reported_pass")


if __name__ == "__main__":
    unittest.main()
