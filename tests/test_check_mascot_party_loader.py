from pathlib import Path
import tempfile
import unittest

from tools import check_mascot_party_loader as loader


class LoaderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.expected = {}
        self.lines = ["linux-vdso.so.1 (0x1234)"]
        for name in sorted(loader.SYSTEM | set(loader.STAGED) | {"libSPDZ.so"}):
            path = root / name
            path.write_bytes(b"\x7fELF synthetic test input")
            self.expected[name] = (path, loader.digest(path))
            self.lines.append(f"{name} => {path} (0x1234)")

    def raw(self, lines):
        return ("\n".join(lines) + "\n").encode()

    def test_exact_resolutions_and_digests(self):
        self.assertEqual(loader.verify_listing(self.raw(self.lines), self.expected), sorted(self.expected))
        target, _ = self.expected["libSPDZ.so"]
        target.write_bytes(b"\x7fELF changed")
        with self.assertRaises(ValueError):
            loader.verify_listing(self.raw(self.lines), self.expected)

    def test_missing_duplicate_unexpected_and_alternate_path(self):
        for changed in (self.lines[:-1], self.lines + self.lines[1:2],
                        self.lines + ["addon.so => /tmp/addon.so (0x1234)"],
                        self.lines + ["libunexpected.so => not found"]):
            with self.subTest(changed=changed[-1]), self.assertRaises(ValueError):
                loader.parse_listing(self.raw(changed))
        alternative = self.expected["libSPDZ.so"][0].parent / "alternate"
        alternative.write_bytes(b"\x7fELF synthetic test input")
        target, _ = self.expected["libSPDZ.so"]
        wrong_paths = [line.replace(str(target), str(alternative)) for line in self.lines]
        with self.assertRaises(ValueError):
            loader.verify_listing(self.raw(wrong_paths), self.expected)


if __name__ == "__main__":
    unittest.main()
