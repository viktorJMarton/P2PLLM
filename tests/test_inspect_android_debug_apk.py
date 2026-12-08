"""Public tiny ZIP fixtures for the product debug APK content check."""

import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZipFile, ZIP_DEFLATED

from tools import inspect_android_debug_apk as audit


class InspectDebugApkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.assets, self.native, self.merged = (base / x for x in ("assets", "native", "merged"))
        for path in (self.assets, self.native, self.merged):
            path.mkdir()
        model = b"small public test model"
        tokenizer = b"{}"
        self.manifest = {"model_bytes": len(model), "model_sha256": hashlib.sha256(model).hexdigest(),
                         "tokenizer_bytes": len(tokenizer), "tokenizer_sha256": hashlib.sha256(tokenizer).hexdigest()}
        for name, data in (("model.pte", model), ("tokenizer.json", tokenizer), ("LICENSE", b"fixture terms"),
                           ("runtime-notices/inventory.json", b"{}")):
            path = self.assets / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        self.elf = b"\x7fELF\x02\x01\x01" + bytes(9) + b"\x03\x00\xb7\x00"
        for name in audit.CORE:
            for path in (self.native, self.merged):
                (path / name).write_bytes(self.elf)
        (self.merged / "libdependency.so").write_bytes(self.elf)
        self.apk = base / "fixture.apk"
        patcher = patch.object(audit, "LICENSE", audit.file_record(self.assets / "LICENSE"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, *, compression=0, extra="", library=None, duplicate=False):
        with ZipFile(self.apk, "w") as archive:
            for name in ("AndroidManifest.xml", "classes.dex", "resources.arsc"):
                archive.writestr(name, b"fixture")
            for path in self.assets.rglob("*"):
                if path.is_file():
                    archive.writestr(audit.ASSET + path.relative_to(self.assets).as_posix(), path.read_bytes(),
                                     compress_type=compression if path.name == "model.pte" else 0)
            for path in self.merged.iterdir():
                data = library if library is not None and path.name == "libdependency.so" else path.read_bytes()
                archive.writestr(audit.NATIVE + path.name, data)
            if extra:
                archive.writestr(extra, self.elf)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr("classes.dex", b"duplicate")

    def inspect(self):
        return audit.inspect(self.apk, self.assets, self.native, self.merged, self.manifest)

    def test_exact_payload_and_no_signature_or_install_claim(self):
        self.write()
        result = self.inspect()
        self.assertEqual(result["status"], "verified_contents")
        self.assertEqual(set(result["libraries"]), audit.CORE | {"libdependency.so"})
        self.assertEqual(result["asset_count"], 4)
        self.assertFalse(result["signature_checked"])
        self.assertFalse(result["installed_or_executed"])

    def test_rejects_compressed_pte_extra_abi_duplicate_and_wrong_architecture(self):
        for options, error in (
            ({"compression": ZIP_DEFLATED}, "uncompressed"),
            ({"extra": "lib/x86_64/libdependency.so"}, "ABI"),
            ({"duplicate": True}, "Duplicate"),
            ({"library": self.elf[:-2] + b"\x3e\x00"}, "AArch64"),
            ({"library": self.elf[:7] + b"\x01" + self.elf[8:]}, "differs from merged bytes"),
        ):
            with self.subTest(options=options), self.assertRaisesRegex(audit.CheckError, error):
                self.write(**options)
                self.inspect()

    def test_model_staging_and_merged_libs_cannot_drift(self):
        self.write()
        (self.assets / "model.pte").write_bytes(b"changed")
        with self.assertRaisesRegex(audit.CheckError, "differs from the pin"):
            self.inspect()
        (self.merged / "libp2p_inference.so").write_bytes(self.elf + b"x")
        with self.assertRaisesRegex(audit.CheckError, "Merged library differs"):
            self.inspect()
