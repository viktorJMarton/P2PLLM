import hashlib
from pathlib import Path
import tempfile
import unittest

from tools import check_mascot_public_w_stage_b as stage
from tools import mascot_compile_probe as program
from tools import projection_public_contract as contract


class StageBTests(unittest.TestCase):
    def schedule(self):
        return "\n".join(["1", "1", stage.NAME + "-0:8415", "1 0", "0",
                          "compile.py " + " ".join(stage.COMPILER_ARGS),
                          f"p:{stage.PRIME}", "opts: ", "sec:40", "lg2:0", "no expections", ""])

    def test_schedule_binds_field_security_and_tape(self):
        text = self.schedule()
        stage.validate_schedule(text.encode("ascii"))
        for old, new in (("sec:40", "sec:39"), (f"p:{stage.PRIME}", "p:2147483647"),
                         ("opts: ", "opts: insecure"), ("-0:8415", "-0:8414")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                stage.validate_schedule(text.replace(old, new).encode("ascii"))

    def test_fixed_signed_oracle(self):
        x, y = stage.fixture()
        self.assertEqual(len(x), 64)
        self.assertEqual(len(y), 128)
        self.assertEqual(stage.hash_json(y), stage.PIN_OUTPUT)
        decoded, _ = contract.decode_owner_output(
            [value % stage.PRIME for value in y], program.DEPTH, program.WIDTH, stage.PRIME,
        )
        self.assertEqual(tuple(y), decoded)

    def test_rejects_changed_or_redirected_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            data = b"fixture"
            pin = hashlib.sha256(data).hexdigest()
            (root / "artifact").write_bytes(data)
            self.assertEqual(stage.read_pinned(root, "artifact", pin), data)
            (root / "alias").symlink_to(root / "artifact")
            with self.assertRaises(ValueError):
                stage.read_pinned(root, "alias", pin)
            (root / "artifact").write_bytes(b"edited")
            with self.assertRaises(ValueError):
                stage.read_pinned(root, "artifact", pin)


if __name__ == "__main__":
    unittest.main()
