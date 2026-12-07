import json
from pathlib import Path
import tempfile
import unittest

from tools import check_mascot_ot_trace as check


class LowerOtTraceTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.trace = self.root / "cmake.trace"

    def run_trace(self, commands, phase="coproto-config", **pins):
        rows = [{"version": {"major": 1, "minor": 2}}]
        rows.extend({"cmd": cmd, "args": args, "file": str(self.root / path)}
                    for cmd, args, path in commands)
        self.trace.write_text("\n".join(map(json.dumps, rows)) + "\n")
        return check.gate(self.trace, self.root, phase, **pins)

    def test_requires_exact_observed_config_paths(self):
        commands = [
            ("find_package", ["Threads"], "CMakeLists.txt"),
            ("find_package", ["macoro"], "CMakeLists.txt"),
            ("find_package", ["function2"], "CMakeLists.txt"),
            ("include", [], "macoro/macoro/macoroConfig.cmake"),
            ("include", [], "stage/lib/cmake/function2/function2Config.cmake"),
            ("execute_process", ["COMMAND", "/usr/bin/cc", "-print-sysroot"], "cmake/Probe.cmake"),
        ]
        result = self.run_trace(commands)
        self.assertEqual(result["packages"], ["Threads", "function2", "macoro"])
        self.assertFalse(result["privacy_verified"])
        with self.assertRaisesRegex(ValueError, "provenance"):
            self.run_trace(commands[:4] + [("include", [], "other/function2Config.cmake")])

    def test_rejects_retrieval_and_unapproved_tools_even_after_allowed_command(self):
        for command in [
            ("FiLe", ["DOWNLOAD"], "CMakeLists.txt"),
            ("FetchContent_MakeAvailable", ["dependency"], "CMakeLists.txt"),
            ("ExternalProject_Add", ["dependency"], "CMakeLists.txt"),
            ("find_package", ["Unexpected"], "CMakeLists.txt"),
            ("execute_process", ["COMMAND", "/usr/bin/cc", "COMMAND", "/usr/bin/git"], "CMakeLists.txt"),
            ("set", [], "thirdparty/getMacoro.cmake"),
        ]:
            with self.subTest(command=command), self.assertRaises(ValueError):
                self.run_trace([command], phase="function-config")

    def test_cryptotools_requires_exact_include_and_toolchain_isa_sources(self):
        args = {"cmake_modules": self.root / "modules", "libdivide_include": self.root / "headers"}
        commands = [("find_package", [p], "CMakeLists.txt") for p in check.PHASE_PACKAGES["crypto-config"]]
        commands.extend(("include", [], path) for path in (
            "coproto/coproto/coprotoConfig.cmake", "macoro/macoro/macoroConfig.cmake",
            "stage/lib/cmake/function2/function2Config.cmake"))
        commands.extend(("try_run", [name], "modules/Internal/CheckSourceRuns.cmake")
                        for name in sorted(check.ISA_TESTS))
        include_options = ["libdivide", "INTERFACE", f"$<BUILD_INTERFACE:{self.root / 'headers'}>",
                           "$<INSTALL_INTERFACE:>"]
        commands.append(("target_include_directories", include_options, "CMakeLists.txt"))
        self.assertIn("coproto", self.run_trace(commands, "crypto-config", **args)["packages"])
        with self.assertRaisesRegex(ValueError, "include path"):
            self.run_trace(commands, "crypto-config", **(args | {"libdivide_include": self.root / "other"}))
        with self.assertRaisesRegex(ValueError, "execution"):
            self.run_trace(commands + [("try_run", ["RUN_UNPLANNED"], "CMakeLists.txt")],
                           "crypto-config", **args)

    def test_requires_nonempty_valid_trace(self):
        with self.assertRaises(ValueError):
            self.run_trace([], phase="function-stage")
        self.trace.write_bytes(b'{"version":{"major":1,"minor":2}}\n' + b"x" * (check.LINE_LIMIT + 1))
        with self.assertRaisesRegex(ValueError, "limits"):
            check.gate(self.trace, self.root, "function-stage")


if __name__ == "__main__":
    unittest.main()
