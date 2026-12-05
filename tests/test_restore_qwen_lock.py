"""Run without network, model data or any venv installation."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools import export_qwen, restore_qwen_lock as lock


class RestoreLockTests(unittest.TestCase):
    def setUp(self):
        self.baseline = json.loads((lock.ROOT / "config/model-baselines.json").read_text(encoding="utf-8"))
        self.resolution = self.baseline["runtime"]["dependency_resolution"]

    def test_exact_published_digest_and_existing_exporter_parse(self):
        raw = lock.render_lock(self.resolution)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), self.resolution["lock_sha256"])
        self.assertNotIn(b"\r", raw)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "requirements.lock"
            path.write_bytes(raw)
            entries = {p["name"]: p for p in self.resolution["packages"]}
            self.assertEqual(set(export_qwen.read_dependency_lock(path, export_qwen.PACKAGES, entries)), set(entries))

    def test_fails_closed_before_writing_on_pin_or_order_change(self):
        edits = (
            lambda r: r["packages"].reverse(),
            lambda r: r["packages"][0].update(sha256="0" * 64),
            lambda r: r["packages"][0].update(name=r["packages"][1]["name"]),
            lambda r: r["packages"][0].update(version="1\n--index-url http://example.invalid"),
            lambda r: r.update(platform="Linux"),
        )
        for edit in edits:
            damaged = deepcopy(self.resolution)
            edit(damaged)
            with self.subTest(edit=edit), self.assertRaises(lock.CheckError):
                lock.render_lock(damaged)

    def test_preserves_existing_different_lock(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "config").mkdir()
            (root / "config/model-baselines.json").write_text(json.dumps(self.baseline), encoding="utf-8")
            self.assertEqual(lock.restore(root), "restored")
            self.assertEqual(lock.restore(root), "already_verified")
            target = root / lock.LOCK
            target.write_bytes(b"existing")
            with self.assertRaisesRegex(lock.CheckError, "existing_wheel_lock_differs"):
                lock.restore(root)
            self.assertEqual(target.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
