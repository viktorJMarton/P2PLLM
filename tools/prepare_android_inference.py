"""Build the pinned JNI adapter and stage verified offline Android assets.

Requires the existing pinned ExecuTorch Android static install. Never exports,
downloads, loads or executes a model. Build output contains no inference data.
"""
import argparse
import json
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import sys

try:
    from build_phone_runner import ROOT, VS, digest, git
    from run_checks import CheckError, execute, safe_path, utc_now, write_json
    from runtime_artifacts import verified_flatc
except ModuleNotFoundError:
    from tools.build_phone_runner import ROOT, VS, digest, git
    from tools.run_checks import CheckError, execute, safe_path, utc_now, write_json
    from tools.runtime_artifacts import verified_flatc

RUNTIME_REVISION = "3b60683923245cf472b7323426920e15623ba361"
LICENSE = (11343, "832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e")
NDK_VERSION = "27.0.12077973"
NDK_RELATIVE = Path(".artifacts/toolchains/android-sdk/ndk") / NDK_VERSION
LINUX_HOST = "linux-x86_64"
LINUX_FLATC_SHA256 = "e4bbd573da16ee5dd5ba35f352f26af517457bab8ce7fe4a0880980143d081a2"


def build_host(system, machine):
    if system == "win32" and machine.lower() in ("amd64", "x86_64"):
        return "windows-x86_64"
    if system == "linux" and machine.lower() == "x86_64":
        return LINUX_HOST
    raise CheckError("Unsupported Android inference build host")


def require_elf(path, machine, label, *, executable=False):
    """Check host/target class and machine, not integrity of an installed tool."""
    if not path.is_file() or (executable and not os.access(path, os.X_OK)):
        raise CheckError(label + " missing or not executable")
    with path.open("rb") as stream:
        header = stream.read(20)
    if (len(header) != 20 or header[:7] != b"\x7fELF\x02\x01\x01"
            or int.from_bytes(header[18:20], "little") != machine):
        raise CheckError(label + " ELF architecture mismatch")


def resolve_build_tools(root, source, ndk, baseline, host):
    """Select explicit local tools; never discover tools by PATH or download."""
    toolchain = safe_path(root, ndk / "build/cmake/android.toolchain.cmake")
    if not toolchain.is_file() or toolchain.stat().st_size == 0:
        raise CheckError("Full pinned Android NDK CMake toolchain missing")
    cxx = safe_path(root, ndk / "toolchains/llvm/prebuilt" / host /
                    "sysroot/usr/lib/aarch64-linux-android/libc++_shared.so")
    if host == LINUX_HOST:
        props = safe_path(root, ndk / "source.properties")
        if not props.is_file() or props.stat().st_size > 8192:
            raise CheckError("Linux Android NDK revision metadata missing or oversized")
        revisions = re.findall(r"^[ \t]*Pkg\.Revision[ \t]*=[ \t]*(.*)$",
                               props.read_text(encoding="utf-8"), flags=re.MULTILINE)
        if [revision.strip() for revision in revisions] != [NDK_VERSION]:
            raise CheckError("Linux Android NDK revision mismatch")
        require_elf(cxx, 183, "NDK arm64 C++ runtime")
        host_dir = Path(".artifacts/toolchains") / LINUX_HOST
        venv = Path(".artifacts/venvs/qwen-export-linux-x86_64")
        cmake = safe_path(root, host_dir / "cmake/bin/cmake")
        ninja = safe_path(root, host_dir / "ninja/ninja")
        python = safe_path(root, venv / "bin/python")
        flatc = safe_path(root, venv / "lib/python3.12/site-packages/executorch/data/bin/flatc")
        flatcc = safe_path(root, source / "third-party/flatcc/bin/flatcc")
        for label, path in (("Linux CMake", cmake), ("Linux Ninja", ninja), ("Linux export Python", python),
                            ("Linux FlatBuffers compiler", flatc), ("Linux flatcc", flatcc)):
            require_elf(path, 62, label, executable=True)
        if digest(flatc) != LINUX_FLATC_SHA256:
            raise CheckError("Linux FlatBuffers compiler hash mismatch")
    elif host == "windows-x86_64":
        python = safe_path(root, ".artifacts/venvs/qwen-export/Scripts/python.exe")
        flatc = safe_path(root, verified_flatc(root, baseline, python)["executable"])
        flatcc = safe_path(root, source / "third-party/flatcc/bin/Release/flatcc.exe")
        if not flatcc.is_file():
            raise CheckError("Existing host flatcc missing")
        cmake, ninja = VS / "CMake/bin/cmake.exe", VS / "Ninja/ninja.exe"
    else:
        raise CheckError("Unsupported Android inference build host")
    return cmake, ninja, python, flatc, flatcc, toolchain, cxx


def linux_package_flags(root, install):
    """Select the staged CMake packages from the Android static build."""
    specs = (("executorch", "lib/cmake/ExecuTorch", "executorch-config.cmake"),
             ("tokenizers", "lib/cmake/tokenizers", "tokenizers-config.cmake"),
             ("gflags", "third-party/gflags", "gflags-config.cmake"))
    flags = ["-DANDROID_STL=c++_shared"]
    for package, subdirectory, config_name in specs:
        config = safe_path(root, install / subdirectory / config_name)
        if not config.is_file() or config.stat().st_size == 0:
            raise CheckError("Pinned Android static package config missing: " + package)
        flags.append(f"-D{package}_DIR={config.parent.as_posix()}")
    return flags


def load_model_manifest(root):
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise CheckError("Duplicate local model manifest field")
            result[key] = value
        return result
    path = safe_path(root, "config/local-inference-model.json")
    if not path.is_file() or not 0 < path.stat().st_size <= 16384:
        raise CheckError("Local model manifest missing or oversized")
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    fields = {"schema_version", "model_revision", "quantization", "source_path", "model_bytes",
              "model_sha256", "tokenizer_source_path", "tokenizer_bytes", "tokenizer_sha256"}
    if not isinstance(data, dict) or set(data) != fields or type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise CheckError("Local model manifest schema mismatch")
    if data["model_revision"] != "c1899de289a04d12100db370d81485cdf75e47ca" or data["quantization"] not in ("8da4w", "int8"):
        raise CheckError("Unsupported local model profile")
    for field in ("model_bytes", "tokenizer_bytes"):
        if type(data[field]) is not int or not 0 < data[field] < 2**63:
            raise CheckError("Invalid local model byte count")
    for field in ("model_sha256", "tokenizer_sha256"):
        if not isinstance(data[field], str) or not re.fullmatch(r"[0-9a-f]{64}", data[field]):
            raise CheckError("Invalid local model hash")
    for field, prefix in (("source_path", ".artifacts/exports/"), ("tokenizer_source_path", ".artifacts/models/")):
        value = data[field]
        if not isinstance(value, str) or not value.startswith(prefix) or "\\" in value or ":" in value or any(p in ("", ".", "..") for p in value.split("/")):
            raise CheckError("Invalid local model artifact path")
        safe_path(root, value)
    return data


def verify_candidate_provenance(root, model, manifest):
    if manifest["quantization"] != "int8":
        return
    path = safe_path(root, model.parent / "export-provenance.json")
    if not path.is_file() or path.stat().st_size > 1024 * 1024:
        raise CheckError("Candidate export provenance missing or oversized")
    provenance = json.loads(path.read_text(encoding="utf-8"))
    if (provenance.get("status") != "exported_not_reference_or_device_verified" or
            provenance.get("model_revision") != manifest["model_revision"] or
            provenance.get("runtime_revision") != RUNTIME_REVISION or
            provenance.get("pte_sha256") != manifest["model_sha256"] or
            provenance.get("pte_size_bytes") != manifest["model_bytes"] or
            provenance.get("actual_export_config", {}).get("qmode") != "int8"):
        raise CheckError("Candidate manifest and actual export provenance differ")


def verify_file(path, expected):
    if not path.is_file() or path.stat().st_size != expected[0] or digest(path) != expected[1]:
        raise CheckError("Artifact missing or hash mismatch")


def verified_copy(source, destination, expected):
    source = safe_path(ROOT, source)
    destination = safe_path(ROOT, destination)
    partial = safe_path(ROOT, destination.with_suffix(destination.suffix + ".partial"))
    verify_file(source, expected)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, partial)
    verify_file(partial, expected)
    partial.replace(destination)


def stage_notices(source, install, ndk, assets):
    """Preserve pinned component notices; inventory is provenance, not legal certification."""
    tokenizer = source / "extension/llm/tokenizers"
    xnn = source / "backends/xnnpack/third-party"
    components = {
        "executorch": (source, False),
        "tokenizers": (tokenizer, False),
        "XNNPACK": (xnn / "XNNPACK", True),
        "pthreadpool": (xnn / "pthreadpool", True),
        "cpuinfo": (xnn / "cpuinfo", True),
        "FP16": (xnn / "FP16", True),
        "FXdiv": (xnn / "FXdiv", True),
        "flatbuffers": (source / "third-party/flatbuffers", True),
        "gflags": (source / "third-party/gflags", True),
        "executorch-json": (source / "third-party/json", True),
        "eigen": (source / "kernels/optimized/third-party/eigen", True),
        **{name: (tokenizer / "third-party" / name, True)
           for name in ("abseil-cpp", "json", "pcre2", "re2", "sentencepiece")},
        "KleidiAI": (install / "kleidiai-source", True),
        "android-ndk-libcxx": (ndk, False),
    }
    inventory = {"schema_version": 1, "scope": "Pinned linked runtime component notices; no legal certification",
                 "runtime_revision": RUNTIME_REVISION, "components": []}
    target = safe_path(ROOT, assets / "runtime-notices")
    for name, (component, recursive) in sorted(components.items()):
        component = safe_path(ROOT, component)
        if not component.is_dir():
            raise CheckError("Runtime notice component missing: " + name)
        candidates = component.rglob("*") if recursive else component.iterdir()
        paths = sorted(p for p in candidates if p.is_file() and (
            p.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", "COPYRIGHT")) or
            any(part.upper() in ("LICENSES", "LICENCES") for part in p.relative_to(component).parts[:-1])))
        if not paths:
            raise CheckError("Runtime component notices missing: " + name)
        record = {"name": name, "source_directory": component.relative_to(ROOT).as_posix(), "files": []}
        if component.is_relative_to(source):
            record["git_revision"] = git(component, "rev-parse", "HEAD")
        elif name == "KleidiAI":
            record["archive_sha256"] = "b147799b94c51f5e57492930bfd9e5294fb7ffe44fee1dbcd3f8048adeedd5e3"
        else:
            record["ndk_version"] = NDK_VERSION
        for path in paths:
            # The pinned RE2 Python notice aliases its root license on Linux.
            # Do not dereference it or duplicate it; the regular root file is in paths.
            if name == "re2" and path == component / "python/LICENSE" and path.is_symlink():
                canonical = safe_path(ROOT, component / "LICENSE")
                if os.readlink(path) == "../LICENSE" and canonical in paths and canonical.is_file():
                    continue
            path = safe_path(ROOT, path)
            relative = Path(name) / path.relative_to(component)
            expected = (path.stat().st_size, digest(path))
            verified_copy(path, target / relative, expected)
            record["files"].append({"path": relative.as_posix(), "bytes": expected[0], "sha256": expected[1]})
        inventory["components"].append(record)
    inventory_path = safe_path(ROOT, target / "inventory.json")
    partial = safe_path(ROOT, target / "inventory.json.partial")
    partial.write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    partial.replace(inventory_path)
    return {"path": inventory_path.relative_to(ROOT).as_posix(), "sha256": digest(inventory_path),
            "components": len(inventory["components"])}


def run(output, jobs):
    output = safe_path(ROOT, output)
    if not output.is_relative_to(ROOT / ".artifacts") or output.exists():
        raise CheckError("Output must be a new .artifacts directory")
    output.mkdir(parents=True)
    report = {"schema_version": 1, "run_kind": "android_jni_build_and_asset_staging",
              "started_at": utc_now(), "status": "failed", "commands": [],
              "runtime_revision": RUNTIME_REVISION, "model_execution": False}
    previous_path = os.environ.get("PATH", "")
    try:
        source = safe_path(ROOT, ".artifacts/native/executorch")
        host = build_host(sys.platform, platform.machine())
        report["build_host"] = host
        host_suffix = "-linux-x86_64" if host == LINUX_HOST else ""
        install = safe_path(ROOT, ".artifacts/native/android-1.5.1" + host_suffix)
        build = safe_path(ROOT, ".artifacts/native/p2p-inference-1" + host_suffix)
        safe_path(ROOT, install / "examples/models/p2p-llama")
        baseline = json.loads((ROOT / "config/model-baselines.json").read_text())
        ndk = safe_path(ROOT, NDK_RELATIVE)
        lock = json.loads((ROOT / "config/development-windows.json").read_text())
        if f"ndk;{NDK_VERSION}" not in lock["android"]:
            raise CheckError("NDK lock mismatch")
        if host == LINUX_HOST:
            # Expose an incomplete NDK or host setup without reading model bytes.
            build_tools = resolve_build_tools(ROOT, source, ndk, baseline, host)
            package_flags = linux_package_flags(ROOT, install)
        else:
            package_flags = [
                f"-Dexecutorch_DIR={(install / 'lib/cmake/ExecuTorch').as_posix()}",
                f"-Dgflags_DIR={(install / 'third-party/gflags').as_posix()}",
            ]
        if baseline["runtime"]["revision"] != RUNTIME_REVISION or git(source, "rev-parse", "HEAD") != RUNTIME_REVISION:
            raise CheckError("Native runtime revision mismatch")
        if git(source, "status", "--porcelain", "--untracked-files=normal"):
            raise CheckError("Native source or submodule modified")
        if any(line.startswith(("+", "U")) for line in git(source, "submodule", "status", "--recursive").splitlines()):
            raise CheckError("Native submodule revision mismatch")
        manifest = load_model_manifest(ROOT)
        model = safe_path(ROOT, manifest["source_path"])
        tokenizer = safe_path(ROOT, manifest["tokenizer_source_path"])
        model_dir = tokenizer.parent
        model_expected = (manifest["model_bytes"], manifest["model_sha256"])
        tokenizer_expected = (manifest["tokenizer_bytes"], manifest["tokenizer_sha256"])
        pinned_model = next(m for m in baseline["models"] if m["repo_id"] == "Qwen/Qwen3-0.6B")
        pinned_tokenizer = next(f for f in pinned_model["files"] if f["path"] == "tokenizer.json")
        if tokenizer_expected != (pinned_tokenizer["size_bytes"], pinned_tokenizer["sha256"]):
            raise CheckError("Local tokenizer manifest differs from pinned revision")
        report["model_manifest_sha256"] = digest(ROOT / "config/local-inference-model.json")
        report["quantization"] = manifest["quantization"]
        verify_candidate_provenance(ROOT, model, manifest)
        for path, expected in ((model, model_expected), (tokenizer, tokenizer_expected), (model_dir / "LICENSE", LICENSE)):
            verify_file(path, expected)
        if host != LINUX_HOST:
            if not (install / "lib/cmake/ExecuTorch/executorch-config.cmake").is_file():
                raise CheckError("Pinned Android static runtime install missing")
            build_tools = resolve_build_tools(ROOT, source, ndk, baseline, host)
        cmake, ninja, python, flatc, flatcc, toolchain, cxx = build_tools
        os.environ["PATH"] = os.pathsep.join((str(ninja.parent), str(cmake.parent), previous_path))

        def phase(name, argv, timeout=300):
            result = execute({"id": name, "argv": [str(x) for x in argv], "timeout_seconds": timeout}, ROOT)
            report["commands"].append(result)
            write_json(output / (name + ".json"), result)
            if result["status"] != "passed":
                raise CheckError("Build phase failed: " + name)

        flags = ["-G", "Ninja", f"-DCMAKE_MAKE_PROGRAM={ninja.as_posix()}",
                 f"-DCMAKE_TOOLCHAIN_FILE={toolchain.as_posix()}", "-DP2P_REQUIRE_ANDROID_TOOLCHAIN=ON",
                 "-DANDROID_ABI=arm64-v8a", "-DANDROID_PLATFORM=android-26", "-DCMAKE_BUILD_TYPE=Release",
                 f"-DCMAKE_INSTALL_PREFIX={install.as_posix()}", f"-DEXECUTORCH_INSTALL={install.as_posix()}",
                 f"-DEXECUTORCH_SOURCE={source.as_posix()}", f"-DPYTHON_EXECUTABLE={python.as_posix()}",
                 f"-DFLATC_EXECUTABLE={flatc.as_posix()}", f"-DFLATCC_EXECUTABLE={flatcc.as_posix()}",
                 *package_flags,
                 "-DEXECUTORCH_BUILD_KERNELS_OPTIMIZED=ON", "-DSUPPORT_REGEX_LOOKAHEAD=ON"]
        phase("jni-configure", [cmake, "-S", ROOT / "native/executorch-adapter", "-B", build, *flags])
        phase("jni-build", [cmake, "--build", build, "--target", "p2p_inference", "--parallel", jobs], 1200)
        binary = safe_path(ROOT, build / "libp2p_inference.so")
        if host == LINUX_HOST:
            require_elf(binary, 183, "Built JNI library")
        native_dir = safe_path(ROOT, "android/app/src/main/jniLibs/arm64-v8a")
        assets = safe_path(ROOT, "android/app/build/generated/localModelAssets/local-model")
        verified_copy(model, assets / "model.pte", model_expected)
        verified_copy(tokenizer, assets / "tokenizer.json", tokenizer_expected)
        verified_copy(model_dir / "LICENSE", assets / "LICENSE", LICENSE)
        report["runtime_notices"] = stage_notices(source, install, ndk, assets)
        binary_expected = (binary.stat().st_size, digest(binary))
        verified_copy(binary, native_dir / binary.name, binary_expected)
        # ExecuTorch links the approved NDK shared C++ runtime.
        verified_copy(cxx, native_dir / cxx.name, (cxx.stat().st_size, digest(cxx)))
        report.update(status="passed", library={"path": (native_dir / binary.name).relative_to(ROOT).as_posix(),
                      "bytes": binary_expected[0], "sha256": binary_expected[1]},
                      assets_directory=assets.relative_to(ROOT).as_posix(),
                      model={"bytes": model_expected[0], "sha256": model_expected[1]},
                      tokenizer={"bytes": tokenizer_expected[0], "sha256": tokenizer_expected[1]})
    except (CheckError, OSError, ValueError, subprocess.SubprocessError) as error:
        report["reason"] = str(error) if type(error) is CheckError else "build_precondition_or_io_failed"
    finally:
        os.environ["PATH"] = previous_path
        report["finished_at"] = utc_now()
        write_json(output / "report.json", report)
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--jobs", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    try:
        raise SystemExit(run(args.output, args.jobs))
    except CheckError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
