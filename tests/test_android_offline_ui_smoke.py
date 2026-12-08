import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import check_android_offline_ui_smoke as smoke


def complete():
    return dict(schema_version=1, apk_sha256=smoke.APK_SHA256, certificate_sha256=smoke.CERT_SHA256,
                install_binding="fresh_install_verified_apk", device_kind="physical_arm64",
                device_family="galaxy_a72_sm_a725f", api_level=34, offline_throughout=True,
                cancel_phase="running", steps=dict.fromkeys(smoke.STEPS, "passed"))


class OfflineSmokeTest(unittest.TestCase):
    def test_artifact_constants_match_verified_packaging_receipt(self):
        src = Path(__file__).resolve().parents[1]
        p = src / "work/WORK-0015-android-local-inference/android-linux-debug-product-receipt-20261208.json"
        r = json.loads(p.read_bytes())
        self.assertEqual(smoke.APK_SHA256, r["apk_contents"]["apk_sha256"])
        self.assertEqual(smoke.CERT_SHA256, r["apk_signature"]["certificate_sha256"])

    def test_pass_is_operator_report_not_attestation(self):
        result = smoke.classify(complete())
        self.assertEqual(result["status"], "operator_reported_pass")
        self.assertIn("not independent device attestation", result["scope"])

    def test_claimed_pass_with_missing_controls_never_counts(self):
        for fields in ({"offline_throughout": False}, {"device_kind": "emulator"},
                       {"install_binding": "conflict"}, {"api_level": 25}, {"apk_sha256": None}):
            with self.subTest(fields=fields):
                self.assertEqual(smoke.classify(complete() | fields)["status"], "inconclusive")

    def test_missed_cancel_is_not_failure_or_pass(self):
        r = complete()
        r["cancel_phase"] = "not_observed"
        r["steps"]["explicit_cancel"] = "not_run"
        self.assertEqual(smoke.classify(r)["missing_steps"], ["explicit_cancel"])
        self.assertEqual(smoke.classify(r)["status"], "inconclusive")

    def test_started_cancel_failure_is_not_missing(self):
        r = complete()
        r["steps"]["explicit_cancel"] = "failed"
        result = smoke.classify(r)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failed_steps"], ["explicit_cancel"])

    def test_rejects_artifact_mismatch_and_uncorroborated_steps(self):
        for change in ({"apk_sha256": "0"*64}, {"cancel_phase": "not_observed"}, {"api_level": True},
                       {"serial": "unwanted"}, {"steps": complete()["steps"] | {"force_stop_empty": "not_run"}}):
            with self.subTest(change=tuple(change)), self.assertRaises(ValueError):
                smoke.classify(complete() | change)

    def test_cli_rejects_duplicate_and_unknown_fields_without_echo(self):
        for raw in ('{"schema_version":1,"schema_version":1}', '{"prompt":"DO_NOT_ECHO"}', ' ' * 4097):
            with self.subTest(size=len(raw)), tempfile.TemporaryDirectory() as d:
                p = Path(d) / "in.json"
                p.write_text(raw)
                r = subprocess.run([sys.executable, smoke.__file__, p], capture_output=True, text=True, check=False)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(json.loads(r.stdout), {"status": "invalid_observation"})
                self.assertEqual(r.stderr, "")


if __name__ == "__main__":
    unittest.main()
