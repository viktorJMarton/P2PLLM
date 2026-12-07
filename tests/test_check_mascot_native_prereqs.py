from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_mascot_native_prereqs as check


class NativePrereqTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.compiler = Path("/opt/synthetic/compiler")

    def test_failed_compile_prevents_link(self):
        with patch.object(check, "phase", return_value="failed") as call:
            result = check.probe(self.compiler, self.directory, "int main(){}\n", ("gmp",))
        self.assertEqual(result, {"compile": "failed", "link": "not_attempted"})
        self.assertEqual(call.call_count, 1)
        self.assertIn("-std=c++20", call.call_args.args[0])

    def test_successful_compile_failed_link_distinct(self):
        with patch.object(check, "phase", side_effect=("ok", "failed")) as call:
            result = check.probe(self.compiler, self.directory, "int main(){}\n", ("gmpxx", "gmp"))
        self.assertEqual(result, {"compile": "ok", "link": "failed"})
        args = call.call_args.args[0]
        self.assertEqual(args[2:4], ["-lgmpxx", "-lgmp"])
        self.assertEqual(len(call.call_args_list), 2)

    def test_no_driver_is_not_a_pass_and_does_not_run_probes(self):
        with patch.object(check, "which", return_value=None), patch.object(check, "probe") as probe:
            result = check.inspect(None, None)
        probe.assert_not_called()
        self.assertEqual(result["status"], "host_prereqs_incomplete")
        self.assertFalse(result["ot_dependency_closure_verified"])
        self.assertFalse(result["probe_executables_run"])
        self.assertFalse(result["runtime_executed"])

    def test_generated_executables_are_never_invoked(self):
        with patch.object(check, "phase", return_value="ok") as call:
            result = check.probe(self.compiler, self.directory, "int main(){}\n", ("ssl", "crypto"))
        self.assertEqual(result["link"], "ok")
        self.assertTrue(all(c.args[0][0] == str(self.compiler) for c in call.call_args_list))


if __name__ == "__main__":
    unittest.main()
