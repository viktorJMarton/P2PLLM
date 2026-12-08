import ctypes
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import measure_native_projection_reference as bench


class NativeFixtureTests(unittest.TestCase):
    def test_exact_input_range_before_int8_conversion(self):
        depth, width = 64, 128
        x, weights = [0] * depth, [(127,) * width] * depth
        for bad in [-128, 128, True]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bench.build_buffers(depth, width, [bad, *x[1:]], weights)
        with self.assertRaises(ValueError):
            bench.build_buffers(depth, width, x, [(-128,) * width, *weights[1:]])
        with self.assertRaises(ValueError):
            bench.build_buffers(depth, width, x, weights[:-1])
        with self.assertRaises(ValueError):
            bench.build_buffers(64, 512, x, weights)

    @unittest.skipUnless(sys.platform == "linux" and shutil.which("gcc"), "Linux GCC required")
    def test_actual_compiled_kernel_exact_for_both_shapes(self):
        with tempfile.TemporaryDirectory() as temp:
            library = Path(temp) / "projection.so"
            source = bench.ROOT / "tools/native_projection_reference.c"
            subprocess.run(["gcc", "-O3", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-fPIC", "-shared", str(source), "-o", str(library)], check=True,
                           timeout=30)
            kernel = bench.load_kernel(library)
            for depth, width in bench.ref.SHAPES:
                with self.subTest(depth=depth, width=width):
                    x = [-127] * depth
                    w = [(127,) * width] * depth
                    args = bench.build_buffers(depth, width, x, w)
                    self.assertEqual(kernel.projection_run(*args), 0)
                    self.assertEqual(list(args[-1]), [-depth * 127**2] * width)
                    elapsed = ctypes.c_uint64()
                    self.assertEqual(kernel.projection_time_batch(*args, ctypes.byref(elapsed)), 0)
                    self.assertGreater(elapsed.value, 0)
                    self.assertEqual(list(args[-1]), [-depth * 127**2] * width)
            self.assertEqual(kernel.projection_run(64, 512, None, None, None), -1)
