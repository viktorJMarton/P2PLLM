"""Boundary checks for verified Android staging; sanitized tiny fixture only."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import subprocess
import runpy
import sys
import unittest
from unittest.mock import patch
from tools import linux_android_sdk as sdk
from tools import prepare_android_inference as staging


class VerifiedStagingTests(unittest.TestCase):
    def model_manifest(self):
        return {"schema_version": 1, "model_revision": "c1899de289a04d12100db370d81485cdf75e47ca",
                "quantization": "8da4w", "source_path": ".artifacts/exports/public/model.pte",
                "model_bytes": 12, "model_sha256": "1" * 64,
                "tokenizer_source_path": ".artifacts/models/public/tokenizer.json",
                "tokenizer_bytes": 14, "tokenizer_sha256": "2" * 64}

    def test_manifest_fails_closed_on_profile_type_hash_and_path_drift(self):
        path = self.root / "config/local-inference-model.json"
        path.parent.mkdir()
        mutations = [("quantization", "unapproved"), ("model_bytes", True),
                     ("model_bytes", 2**63), ("model_sha256", "invalid"),
                     ("schema_version", 1.0), ("source_path", ".artifacts/exports/../credentials/key"),
                     ("source_path", ".artifacts/credentials/private.pte"), ("extra", "field")]
        for key, value in mutations:
            data = self.model_manifest()
            data[key] = value
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.subTest(field=key, value=value), self.assertRaises(staging.CheckError):
                staging.load_model_manifest(self.root)
        data = self.model_manifest()
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(staging.load_model_manifest(self.root), data)
        path.write_text(json.dumps(data)[:-1] + ',"model_bytes":99}', encoding="utf-8")
        with self.assertRaises(staging.CheckError):
            staging.load_model_manifest(self.root)

    def test_candidate_cannot_stage_a_different_profile_or_artifact(self):
        manifest = self.model_manifest()
        manifest["quantization"] = "int8"
        model = self.root / manifest["source_path"]
        model.parent.mkdir(parents=True)
        path = model.parent / "export-provenance.json"
        provenance = {"status": "exported_not_reference_or_device_verified",
            "model_revision": manifest["model_revision"], "runtime_revision": staging.RUNTIME_REVISION,
            "pte_sha256": manifest["model_sha256"], "pte_size_bytes": manifest["model_bytes"],
            "actual_export_config": {"qmode": "int8"}}
        path.write_text(json.dumps(provenance), encoding="utf-8")
        staging.verify_candidate_provenance(self.root, model, manifest)
        for field, value in (("status", "failed"), ("pte_sha256", "3" * 64),
                             ("actual_export_config", {"qmode": "8da4w"})):
            changed = {**provenance, field: value}
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaises(staging.CheckError):
                staging.verify_candidate_provenance(self.root, model, manifest)

    def directory_link(self, link, target):
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                           capture_output=True, check=True, timeout=10)
        self.addCleanup(link.unlink if os.name != "nt" else lambda: os.rmdir(link))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "workspace"
        self.root.mkdir()
        self.patcher = patch.object(staging, "ROOT", self.root)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.source = self.root / "source"
        self.source.write_bytes(b"sanitized fixture")
        self.expected = (self.source.stat().st_size, hashlib.sha256(self.source.read_bytes()).hexdigest())

    def test_copy_verified_then_replaces_existing(self):
        destination = self.root / "assets/model"
        staging.verified_copy(self.source, destination, self.expected)
        self.assertEqual(destination.read_bytes(), b"sanitized fixture")
        self.assertFalse(destination.with_suffix(".partial").exists())

    def test_mismatch_does_not_replace_destination(self):
        destination = self.root / "model"
        destination.write_bytes(b"keep")
        with self.assertRaises(staging.CheckError):
            staging.verified_copy(self.source, destination, (1, "0" * 64))
        self.assertEqual(destination.read_bytes(), b"keep")

    def test_rejects_explicit_external_destination_and_source(self):
        outside = self.base / "outside"
        outside.write_bytes(b"keep")
        with self.assertRaises(staging.CheckError):
            staging.verified_copy(self.source, outside, self.expected)
        with self.assertRaises(staging.CheckError):
            staging.verified_copy(outside, self.root / "model", self.expected)
        self.assertEqual(outside.read_bytes(), b"keep")

    def test_partial_symlink_cannot_redirect_write(self):
        outside = self.base / "outside"
        outside.mkdir()
        partial = self.root / "model.partial"
        self.directory_link(partial, outside)
        with self.assertRaises(staging.CheckError):
            staging.verified_copy(self.source, self.root / "model", self.expected)
        self.assertEqual(list(outside.iterdir()), [])

    def test_nested_cmake_output_checks_before_execute(self):
        install = self.root / ".artifacts/native/android-1.5.1"
        install.mkdir(parents=True)
        outside = self.base / "outside-dir"
        outside.mkdir()
        self.directory_link(install / "examples", outside)
        with patch.object(staging, "build_host", return_value="windows-x86_64"), \
                patch.object(staging, "execute") as execute:
            self.assertEqual(staging.run(".artifacts/checks/negative", 1), 1)
            execute.assert_not_called()
        report = json.loads((self.root / ".artifacts/checks/negative/report.json").read_text())
        self.assertIn("Symlink and junction", report["reason"])
        self.assertEqual(list(outside.iterdir()), [])

    def test_notice_inventory_repeated_staging_is_identical(self):
        source, install, ndk = (self.root / name for name in ("source-tree", "install", "ndk"))
        component_paths = [source, source / "extension/llm/tokenizers", ndk, install / "kleidiai-source"]
        component_paths += [source / "backends/xnnpack/third-party" / name for name in
                            ("XNNPACK", "pthreadpool", "cpuinfo", "FP16", "FXdiv")]
        component_paths += [source / "third-party" / name for name in ("flatbuffers", "gflags", "json")]
        component_paths += [source / "kernels/optimized/third-party/eigen"]
        component_paths += [source / "extension/llm/tokenizers/third-party" / name for name in
                            ("abseil-cpp", "json", "pcre2", "re2", "sentencepiece")]
        for component in component_paths:
            component.mkdir(parents=True, exist_ok=True)
            (component / "LICENSE").write_bytes(b"sanitized notice")
        assets = self.root / "assets"
        re2 = source / "extension/llm/tokenizers/third-party/re2"
        with patch.object(staging, "git", return_value=staging.RUNTIME_REVISION):
            first = staging.stage_notices(source, install, ndk, assets)
            original = (self.root / first["path"]).read_bytes()
            second = staging.stage_notices(source, install, ndk, assets)
        self.assertEqual(first, second)
        self.assertEqual(first["components"], 18)
        self.assertEqual(original, (self.root / second["path"]).read_bytes())
        self.assertFalse((assets / "runtime-notices/inventory.json.partial").exists())
        if os.name != "nt":
            alias = re2 / "python/LICENSE"
            alias.parent.mkdir()
            alias.symlink_to("../LICENSE")
            with patch.object(staging, "git", return_value=staging.RUNTIME_REVISION):
                self.assertEqual(staging.stage_notices(source, install, ndk, assets), first)
                self.assertFalse((assets / "runtime-notices/re2/python/LICENSE").exists())
                alias.unlink()
                (alias.parent / "NOTICE").write_bytes(b"not the canonical license")
                alias.symlink_to("NOTICE")
                with self.assertRaisesRegex(staging.CheckError, "Symlink and junction"):
                    staging.stage_notices(source, install, ndk, assets)


class LinuxBuildToolsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.ndk = self.root / staging.NDK_RELATIVE
        self.source = self.root / ".artifacts/native/executorch"
        self.host = self.root / ".artifacts/toolchains/linux-x86_64"
        self.venv = self.root / ".artifacts/venvs/qwen-export-linux-x86_64"
        self.cmaketoolchain = self.ndk / "build/cmake/android.toolchain.cmake"
        self.cxx = self.ndk / "toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so"
        self.tools = (self.host / "cmake/bin/cmake", self.host / "ninja/ninja",
                      self.venv / "bin/python",
                      self.venv / "lib/python3.12/site-packages/executorch/data/bin/flatc",
                      self.source / "third-party/flatcc/bin/flatcc")
        self.properties = self.ndk / "source.properties"
        self.write(self.cmaketoolchain, b"fixture, not an actual toolchain")
        self.write(self.properties, b"Pkg.Revision = 27.0.12077973\n")
        self.elf(self.cxx, 183)
        for tool in self.tools:
            self.elf(tool, 62)
        patcher = patch.object(staging, "LINUX_FLATC_SHA256", staging.digest(self.tools[3]))
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, path, raw):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def elf(self, path, machine):
        # Header-only classification fixture; never run it.
        self.write(path, b"\x7fELF\x02\x01\x01" + bytes(11) + machine.to_bytes(2, "little"))
        path.chmod(0o755)

    def resolve(self):
        return staging.resolve_build_tools(self.root, self.source, self.ndk, {}, staging.LINUX_HOST)

    def test_selects_explicit_linux_tools_and_target_libcxx(self):
        self.assertEqual(self.resolve(), (*self.tools, self.cmaketoolchain, self.cxx))
        self.assertEqual(staging.build_host("win32", "AMD64"), "windows-x86_64")
        self.assertEqual(staging.build_host("linux", "x86_64"), staging.LINUX_HOST)
        for system, machine in (("linux", "aarch64"), ("darwin", "x86_64"), ("win32", "ARM64")):
            with self.subTest(system=system, machine=machine), self.assertRaises(staging.CheckError):
                staging.build_host(system, machine)

    def test_uses_shared_cpp_and_only_the_target_package_configs(self):
        install = self.root / ".artifacts/native/android-1.5.1-linux-x86_64"
        exc = install / "lib/cmake/ExecuTorch/executorch-config.cmake"
        tok = install / "lib/cmake/tokenizers/tokenizers-config.cmake"
        gflags = install / "third-party/gflags/gflags-config.cmake"
        for path in (exc, tok, gflags):
            self.write(path, b"# fixture")
        self.assertEqual(staging.linux_package_flags(self.root, install), [
            "-DANDROID_STL=c++_shared",
            f"-Dexecutorch_DIR={exc.parent.as_posix()}",
            f"-Dtokenizers_DIR={tok.parent.as_posix()}",
            f"-Dgflags_DIR={gflags.parent.as_posix()}",
        ])
        for name, path in (("executorch", exc), ("tokenizers", tok), ("gflags", gflags)):
            path.unlink()
            with self.subTest(package=name), self.assertRaisesRegex(staging.CheckError, f"config missing: {name}"):
                staging.linux_package_flags(self.root, install)
            path.touch()
            with self.assertRaisesRegex(staging.CheckError, f"config missing: {name}"):
                staging.linux_package_flags(self.root, install)
            path.write_bytes(b"# fixture")

    def test_missing_target_package_stops_before_model_and_cmake(self):
        for name, data in (("model-baselines.json", {}),
                           ("development-windows.json", {"android": [f"ndk;{staging.NDK_VERSION}"]})):
            self.write(self.root / "config" / name, json.dumps(data).encode())
        install = self.root / ".artifacts/native/android-1.5.1-linux-x86_64"
        self.write(install / "lib/cmake/ExecuTorch/executorch-config.cmake", b"# fixture")
        self.write(install / "third-party/gflags/gflags-config.cmake", b"# fixture")
        with patch.object(staging, "ROOT", self.root), \
                patch.object(staging, "build_host", return_value=staging.LINUX_HOST), \
                patch.object(staging, "execute") as execute, \
                patch.object(staging, "load_model_manifest") as load:
            self.assertEqual(staging.run(".artifacts/checks/no-tokenizers", 1), 1)
            execute.assert_not_called()
            load.assert_not_called()
        report = json.loads((self.root / ".artifacts/checks/no-tokenizers/report.json").read_text())
        self.assertEqual(report["reason"], "Pinned Android static package config missing: tokenizers")
        self.assertEqual(report["commands"], [])
        self.assertFalse(report["model_execution"])

    def test_requires_full_ndk_and_unambiguous_revision(self):
        original = self.cmaketoolchain.read_bytes()
        self.cmaketoolchain.unlink()
        with self.assertRaisesRegex(staging.CheckError, "Full pinned Android NDK"):
            self.resolve()
        self.cmaketoolchain.write_bytes(original)
        self.properties.write_bytes(b"Pkg.Revision=27.0.12077973\nPkg.Revision=27.1.12297006\n")
        with self.assertRaisesRegex(staging.CheckError, "revision mismatch"):
            self.resolve()
        self.properties.write_bytes(b"Pkg.Revision=27.0.12077973\nPkg.Revision=invalid value\n")
        with self.assertRaisesRegex(staging.CheckError, "revision mismatch"):
            self.resolve()

    def test_rejects_host_target_mix_and_altered_flatc(self):
        self.elf(self.cxx, 62)
        with self.assertRaisesRegex(staging.CheckError, r"C\+\+ runtime ELF architecture mismatch"):
            self.resolve()
        self.elf(self.cxx, 183)
        flatcc = self.tools[-1]
        self.elf(flatcc, 183)
        with self.assertRaisesRegex(staging.CheckError, "Linux flatcc ELF architecture mismatch"):
            self.resolve()
        self.elf(flatcc, 62)
        flatc = self.tools[-2]
        flatc.write_bytes(flatc.read_bytes() + b"changed hash")
        with self.assertRaisesRegex(staging.CheckError, "FlatBuffers compiler hash mismatch"):
            self.resolve()

    @unittest.skipUnless(sys.platform == "linux", "Linux build entry test")
    def test_requires_prepare_success_and_uses_same_ndk_for_rust(self):
        script = Path(__file__).resolve().parents[1] / "tools/build_android.py"
        # Exercise the x86-64 SDK preflight even when the tests run on arm64.
        with patch.dict(sys.modules, {"prepare_android_inference": staging, "linux_android_sdk": sdk}), \
                patch("platform.machine", return_value="x86_64"), \
                patch.dict(os.environ, {"ANDROID_NDK_HOME": "/other/ndk", "ANDROID_NDK_ROOT": "/other/root",
                                        "ANDROID_HOME": "/other/sdk", "ANDROID_SDK_ROOT": "/other/sdk2"}), \
                patch.object(sdk, "preflight", return_value=script.parents[1] / sdk.SDK_RELATIVE) as preflight:
            with patch("subprocess.run") as run, patch("sys.stderr"):
                preflight.side_effect = staging.CheckError("Test: SDK missing")
                with self.assertRaises(SystemExit) as result:
                    runpy.run_path(str(script), run_name="__main__")
                self.assertEqual(result.exception.code, 2)
                run.assert_not_called()
            preflight.side_effect = None
            with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1)) as run:
                with self.assertRaises(SystemExit) as result:
                    runpy.run_path(str(script), run_name="__main__")
                self.assertEqual(result.exception.code, 1)
                self.assertEqual(run.call_count, 1)
                self.assertTrue(run.call_args.args[0][1].endswith("prepare_android_inference.py"))
            with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run:
                with self.assertRaises(SystemExit) as result:
                    runpy.run_path(str(script), run_name="__main__")
                self.assertEqual(result.exception.code, 0)
                self.assertEqual(run.call_count, 2)
                command, = run.call_args.args
                self.assertEqual(command, ["bash", str(script.parent / "build-android.sh")])
                self.assertEqual(run.call_args.kwargs["env"]["ANDROID_NDK_HOME"],
                                 str(script.parents[1] / staging.NDK_RELATIVE))
                self.assertEqual(run.call_args.kwargs["env"]["ANDROID_NDK_ROOT"],
                                 run.call_args.kwargs["env"]["ANDROID_NDK_HOME"])
                self.assertEqual(run.call_args.kwargs["env"]["ANDROID_HOME"],
                                 str(script.parents[1] / sdk.SDK_RELATIVE))
                self.assertEqual(run.call_args.kwargs["env"]["ANDROID_SDK_ROOT"],
                                 run.call_args.kwargs["env"]["ANDROID_HOME"])
                self.assertEqual(os.environ["ANDROID_NDK_HOME"], "/other/ndk")


if __name__ == "__main__":
    unittest.main()
