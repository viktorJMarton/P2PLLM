import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CC = shutil.which("cc")


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64" and CC,
                     "requires native Linux x86-64 C compiler")
class SocketDenyBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.bin = Path(temp.name) / "build-wrap"
        subprocess.run([CC, "-std=c17", "-O2", "-Wall", "-Wextra", "-Werror",
                        str(ROOT/"tools/socket_deny_build.c"), "-o", str(cls.bin)],
                       check=True, capture_output=True, timeout=20)

    def test_inherited_filter_blocks_socket_families_in_grandchild(self):
        code = """
import errno, socket, subprocess, sys
for args in ((socket.AF_INET, socket.SOCK_STREAM), (socket.AF_INET6, socket.SOCK_DGRAM),
             (socket.AF_UNIX, socket.SOCK_STREAM)):
    try: socket.socket(*args)
    except OSError as e: assert e.errno == errno.ENETDOWN, e
    else: raise AssertionError("unrestricted socket")
try: socket.socketpair()
except OSError as e: assert e.errno == errno.ENETDOWN, e
else: raise AssertionError("unrestricted socketpair")
"""
        launch = f"import subprocess,sys; subprocess.run([sys.executable,'-I','-c',{code!r}],check=True)"
        subprocess.run([str(self.bin), sys.executable, "-I", "-c", launch],
                       stdin=subprocess.DEVNULL, check=True, capture_output=True, timeout=15)

    def test_inherited_descriptors_and_environment_are_removed(self):
        with tempfile.TemporaryFile() as f:
            code = """
import errno, os, sys
try: os.fstat(int(sys.argv[1]))
except OSError as e: assert e.errno == errno.EBADF
else: raise AssertionError("inherited extra FD")
assert "BUILD_CANARY" not in os.environ
"""
            subprocess.run([str(self.bin), sys.executable, "-I", "-c", code, str(f.fileno())],
                           pass_fds=(f.fileno(),), env=os.environ | {"BUILD_CANARY": "not-retained"},
                           stdin=subprocess.DEVNULL, check=True, capture_output=True, timeout=15)

    def test_socket_stdio_refused_and_command_not_launched(self):
        left, right = socket.socketpair()
        with left, right:
            result = subprocess.run([str(self.bin), sys.executable, "-I", "-c", "print('not run')"],
                                    stdin=right, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)
        self.assertIn(b"socket-backed standard streams", result.stderr)

    def test_trusted_local_compiler_still_builds(self):
        with tempfile.TemporaryDirectory() as folder:
            source, obj = (Path(folder)/f"smoke.{suffix}" for suffix in ("c", "o"))
            source.write_text("int lab_probe(void){ return 49; }\n")
            subprocess.run([str(self.bin), CC, "-c", str(source), "-o", str(obj)],
                           stdin=subprocess.DEVNULL, check=True, capture_output=True, timeout=15)
            self.assertTrue(obj.read_bytes().startswith(b"\x7fELF"))


if __name__ == "__main__":
    unittest.main()
