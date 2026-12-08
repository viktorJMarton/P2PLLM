from pathlib import Path
import tempfile
import unittest

from tools.check_mascot_party_make_trace import classify


class PartyMakeTraceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.trace = Path(tmp.name) / "trace"

    def classify(self, body):
        self.trace.write_text(body, encoding="utf-8")
        return classify(self.trace)

    def test_scoped_compile_and_final_link(self):
        data = self.classify(
            "Makefile:102: update target 'OT/OTExtensionWithMatrix.o' due to: target does not exist\n"
            "/usr/bin/c++ -o OT/OTExtensionWithMatrix.o OT/OTExtensionWithMatrix.cpp -MMD -c\n"
            "Makefile:258: update target 'mascot-party.x' due to: OT/OTExtensionWithMatrix.o\n"
            "/usr/bin/c++ -o mascot-party.x OT/OTExtensionWithMatrix.o\n"
        )
        self.assertEqual(data["compile_recipes"], 1)
        self.assertEqual(data["link_recipes"], ["mascot-party.x"])
        self.assertFalse(data["runtime_executed"])

    def test_refuses_unexpected_command_and_wrong_targets(self):
        line = "Makefile:102: update target 'OT/BaseOT.o' due to: target does not exist\n"
        for text in (
            "Makefile:350: update target 'deps/SimpleOT/Makefile' due to: missing\n"
            "git submodule update\n",
            line + "make -C deps/SimpleOT\n",
            line + "/usr/bin/c++ -o other.o OT/BaseOT.cpp -c\n",
            line + "/usr/bin/c++ -o OT/BaseOT.o OT/BaseOT.cpp -c && touch other\n",
            line + "/usr/bin/c++ -o OT/BaseOT.o OT/BaseOT.cpp\n",
            line,
            line * 2,
        ):
            with self.subTest(text=text), self.assertRaises((ValueError, IndexError)):
                self.classify(text)


if __name__ == "__main__":
    unittest.main()
