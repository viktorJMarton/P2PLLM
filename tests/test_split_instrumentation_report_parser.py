import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools import check_split_instrumentation_report as report


BLOCK = "".join(f"{report.STATUS}{k}={report.CASE[k]}\n" for k in sorted(report.CASE))
START = BLOCK + report.STATUS_CODE + "1\n"
END = BLOCK + report.STATUS_CODE + "0\n"
FINAL = f"{report.RESULT}passed_cases=8\n{report.RESULT}status=verified\n{report.RESULT_CODE}-1\n"
PASS = START + END + FINAL


class SplitInstrumentationReportTests(unittest.TestCase):
    def test_exact_status_bundles_and_crlf(self):
        for text in (PASS, PASS.replace("\n", "\r\n")):
            parsed = report.parse(text.encode())
            self.assertEqual(parsed["reported_passed_cases"], 8)
            self.assertFalse(parsed["device_attested"])
            self.assertFalse(parsed["artifact_identity_attested"])

    def test_no_fake_final_or_duplicated_run(self):
        for text in (FINAL, START + FINAL, PASS + PASS, PASS[:-1], PASS + "unexpected\n",
                     END + START + FINAL, START + (END.replace("current=1", "current=2")) + FINAL):
            with self.assertRaises(report.ReportError):
                report.parse(text.encode())

    def test_mismatch_and_error_fixture_not_ok_even_with_count_eight(self):
        for text in (PASS.replace("status=verified", "status=lab_error"),
                     PASS.replace("passed_cases=8", "passed_cases=7"),
                     PASS.replace(report.STATUS_CODE + "0", report.STATUS_CODE + "-2"),
                     PASS.replace(report.RESULT_CODE + "-1", report.RESULT_CODE + "0"),
                     PASS.replace("status=verified", "status=verified\n" + report.RESULT + "failure_type=boom")):
            with self.assertRaises(report.ReportError):
                report.parse(text.encode())

    def test_duplicate_fields_and_control_bytes_are_rejected(self):
        for raw in ((START + BLOCK + END + FINAL).encode(), PASS.encode().replace(b"\n", b"\0", 1),
                    b"\xff", b"a" * (report.LIMIT + 1)):
            with self.assertRaises(report.ReportError):
                report.parse(raw)

    def test_cli_does_not_echo_unexpected_fields_or_claim_result(self):
        with tempfile.TemporaryDirectory() as work:
            p = Path(work) / "trial"
            p.write_text(START + END + FINAL.replace("verified", "do-not-echo"), encoding="ascii")
            result = subprocess.run([sys.executable, report.__file__, p],
                                    capture_output=True, check=False, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertNotIn(b"do-not-echo", result.stderr)
