import json
from pathlib import Path
import tempfile
import unittest

from tools import check_mascot_libote_config as check


class LiboteConfigTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "fixture"

    def test_header_uses_effective_pprf_and_rejects_ambiguous_values(self):
        self.path.write_text("#define ENABLE_PPRF true\n/* #undef ENABLE_MOCK_OT */\n")
        expected = {"ENABLE_PPRF": "true", "ENABLE_MOCK_OT": None}
        check.check_header(self.path, expected)
        for bad in ("#define ENABLE_PPRF OFF\n/* #undef ENABLE_MOCK_OT */\n",
                    "#define ENABLE_PPRF true\n#define ENABLE_MOCK_OT 0\n",
                    "#define ENABLE_PPRF true\n#define ENABLE_PPRF true\n/* #undef ENABLE_MOCK_OT */\n"):
            self.path.write_text(bad)
            with self.assertRaises(ValueError):
                check.check_header(self.path, expected)

    def test_trace_binds_imported_archive_include_and_helper(self):
        helper = self.root / "helper.cmake"
        include, archive = self.root / "include", self.root / "lib/libsodium.a"
        good = [
            {"cmd": "add_library", "args": ["sodium", "STATIC", "IMPORTED"], "file": str(helper)},
            {"cmd": "set_property", "args": ["TARGET", "sodium", "PROPERTY", "IMPORTED_LOCATION",
                                              str(archive)], "file": str(helper)},
            {"cmd": "target_include_directories", "args": ["sodium", "INTERFACE",
                f"$<BUILD_INTERFACE:{include}>", "$<INSTALL_INTERFACE:>"], "file": str(helper)},
        ]

        def verify(rows):
            self.path.write_text("\n".join(map(json.dumps, [{}] + rows)) + "\n")
            check.check_sodium_trace(self.path, helper, include, archive)

        verify(good)
        for bad in (good[:-1], good + good[:1],
                    [good[0] | {"file": "/wrong/cmake/helper.cmake"}] + good[1:],
                    good[:1] + [good[1] | {"args": good[1]["args"][:-1] + ["/host/libsodium.a"]}] + good[2:]):
            with self.assertRaises(ValueError):
                verify(bad)


if __name__ == "__main__":
    unittest.main()
