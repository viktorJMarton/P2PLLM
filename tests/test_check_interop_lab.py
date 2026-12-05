"""Host launcher selection only; loopback tests live in tests/interop."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_interop_lab as lab


class InteropLabLauncherTests(unittest.TestCase):
    def test_selects_both_fresh_profile_binary_paths_not_env_overrides(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            target = root / lab.BUILD_DIR / "debug"
            target.mkdir(parents=True)
            suffix = ".exe" if os.name == "nt" else ""
            for name in lab.BINS.values():
                (target / (name + suffix)).touch()
            fake_env = {var: "not-the-test-binary" for var in lab.BINS}
            env = lab.test_environment(root, fake_env)
            for var, name in lab.BINS.items():
                self.assertEqual(env[var], str(target / (name + suffix)))
            with patch.object(lab.subprocess, "run") as subprocess:
                subprocess.return_value.returncode = 7
                self.assertEqual(lab.run(root), 7)
                args, kwargs = subprocess.call_args
                self.assertEqual(args[0][4:6], ["-s", "tests/interop"])
                self.assertEqual(kwargs["cwd"], root)
                for var in lab.BINS:
                    self.assertEqual(kwargs["env"][var], env[var])

    def test_missing_binary_fails_before_executing_any_subprocess(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(lab.subprocess, "run") as subprocess:
            with self.assertRaisesRegex(lab.CheckError, "interop_lab_build_missing"):
                lab.run(Path(temporary).resolve())
            subprocess.assert_not_called()


if __name__ == "__main__":
    unittest.main()
