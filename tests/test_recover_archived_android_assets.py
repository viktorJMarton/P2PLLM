import hashlib
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile

from tools import recover_archived_android_assets as recovery


class ArchivedAndroidAssetTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.apk = self.root / "archive.apk"
        self.output = self.root / "new-assets"
        self.samples = {"model.pte": b"model fixture", "tokenizer.json": b"{}"}
        self.pins = {name: (len(data), hashlib.sha256(data).hexdigest())
                     for name, data in self.samples.items()}

    def write_apk(self, outputs=None, compress=zipfile.ZIP_STORED):
        with zipfile.ZipFile(self.apk, "w", compression=compress) as bundle:
            bundle.writestr("classes.dex", b"never extracted")
            bundle.writestr("../outside", b"never extracted")
            for name, data in (outputs if outputs is not None else self.samples.items()):
                bundle.writestr(recovery.PREFIX + name, data)
        return self.apk.stat().st_size, hashlib.sha256(self.apk.read_bytes()).hexdigest()

    def test_selects_two_unmodified_assets_and_nothing_executable(self):
        result = recovery.recover(self.apk, self.output, self.write_apk(), self.pins)
        self.assertEqual(result["status"], "verified_archived_inputs_only")
        self.assertFalse(result["apk_installed_or_executed"])
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, self.samples)
        self.assertFalse((self.root / "outside").exists())

    def test_wrong_archive_never_creates_output(self):
        size, digest = self.write_apk()
        for pin in ((size + 1, digest), (size, "a" * 64)):
            with self.assertRaisesRegex(recovery.CheckError, "archived byte identity"):
                recovery.recover(self.apk, self.output, pin, self.pins)
            self.assertFalse(self.output.exists())

    def test_rejects_missing_duplicate_or_compressed_assets(self):
        duplicate = list(self.samples.items()) + [("model.pte", self.samples["model.pte"])]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            for outputs, compression in ((duplicate, zipfile.ZIP_STORED),
                                         ([("model.pte", self.samples["model.pte"])], zipfile.ZIP_STORED),
                                         (None, zipfile.ZIP_DEFLATED)):
                pin = self.write_apk(outputs, compression)
                with self.assertRaisesRegex(recovery.CheckError, "unexpected archived model asset"):
                    recovery.recover(self.apk, self.output, pin, self.pins)
                self.assertFalse(self.output.exists())

    def test_second_asset_hash_failure_cleans_entire_output(self):
        pin = self.write_apk(list((self.samples | {"tokenizer.json": b"[]"}).items()))
        with self.assertRaisesRegex(recovery.CheckError, "asset hash mismatch"):
            recovery.recover(self.apk, self.output, pin, self.pins)
        self.assertFalse(self.output.exists())

    def test_destination_never_replaces_existing_files(self):
        self.output.mkdir()
        (self.output / "model.pte").write_bytes(b"untouched")
        with self.assertRaises(FileExistsError):
            recovery.recover(self.apk, self.output, self.write_apk(), self.pins)
        self.assertEqual((self.output / "model.pte").read_bytes(), b"untouched")

    def test_repo_manifest_matches_the_historical_exact_inputs(self):
        self.assertEqual(recovery.current_input_pins(recovery.ROOT), recovery.ARCHIVED_INPUTS)
