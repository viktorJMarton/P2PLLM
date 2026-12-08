import hashlib
from pathlib import Path
import tempfile
import unittest

from tools.audit_archived_qwen_operator_coverage import compare_native, digest, static_status


class StaticQwenInventoryTests(unittest.TestCase):
    def test_digest_rejects_same_length_mutation(self):
        with tempfile.TemporaryDirectory() as workdir:
            path = Path(workdir) / "fixture"
            pin = hashlib.sha256(b"data").hexdigest()
            path.write_bytes(b"data")
            self.assertEqual(digest(path, pin, size=4), {"bytes": 4, "sha256": pin})
            path.write_bytes(b"date")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                digest(path, pin, size=4)

    def test_wrong_elf_rejected_before_tool_invocation(self):
        with tempfile.TemporaryDirectory() as workdir:
            path = Path(workdir) / "fixture"
            path.write_bytes(b"not an ELF")
            with self.assertRaisesRegex(ValueError, "AArch64 ET_DYN"):
                compare_native(path, Path(workdir) / "must not invoke", {"operators": {}})

    def test_no_vacuous_static_pass_or_missing_operation(self):
        self.assertEqual(static_status({}), "static_gap")
        self.assertEqual(static_status({"ops": {"present": True}, "delegate": {}}), "static_gap")
        self.assertEqual(static_status({"ops": {"missing": False}, "delegate": {"api": True}}),
                         "static_gap")
        self.assertEqual(static_status({"ops": {"op": True}, "delegate": {"api": True}}),
                         "static_names_present")
