# Linux host production JNI and Qwen staging (2026-12-08)

WORK-0015, run `goal-android-linux-wrapper-20261208`, source parent
`6df71adba2b315e9ff504a21248a034d9b619a06`.

## Change

The production Android staging entry point `tools/prepare_android_inference.py`
now configures the Linux consumer exactly as in the
[G111 link](android-linux-static-runtime-20261208.md): shared C++ STL and
explicit Android ExecuTorch, tokenizers and gflags CMake package directories.
The official NDK otherwise defaults to static C++ for that toolchain. The
Linux wrapper checks all three target configs before model access or CMake;
the runtime build also requires the installed tokenizer export. After linking
the wrapper requires an AArch64 ELF before writing the JNI and model payload.
Existing Windows configuration is unchanged.
During notice staging, the pinned RE2 Linux checkout exposes
`python/LICENSE -> ../LICENSE`. A precheck originally stopped on this alias.
The wrapper now copies the checked regular root `LICENSE` once without
dereferencing the alias. Other notice symlinks remain rejected. On the real
source trees the corrected notice precheck walked 18 components and staged
46 regular notice files.

## Procedure

Rehydrate the exact approved Linux NDK r27 archive, pinned dependencies and
the real [static runtime install](android-linux-static-runtime-20261208.md).
Keep the binary host tools and the clean pinned ExecuTorch source within the
project for the consumer's contained path checks. The production static build
uses the full export environment, not the consumer's minimal Linux host
Python/verified FlatBuffers fixture. Stage only the exact PTE and tokenizer
from the [archived APK recovery](android-archived-qwen-operator-inventory-20261208.md),
plus the pinned Qwen license. Do not copy the old JNI from the APK.

```sh
python3 tools/prepare_android_inference.py \
  --output .artifacts/checks/g112-linux-wrapper
```

Unit tests check the explicit shared STL and all three config paths, reject
missing and empty configs, and show that an absent tokenizers package stops
before reading the model manifest or invoking the build. They also verify that
the RE2 alias adds no staged copy and that changing its target is rejected.
On the actual Linux entry point, with the host tools ready but before the
static install ran, exit 1 reported the missing ExecuTorch package with zero
build commands.

## Observed production staging

The real Python wrapper passed both JNI configure and build with the freshly
built Android API 26/arm64 static runtime. The consumer CMake cache pointed
at the intended ExecuTorch, tokenizers and gflags package directories. LLVM
ELF inspection confirmed AArch64, both Android JNI exports, an actual
`libc++_shared.so` dependency, and no RPATH/RUNPATH. All 13 exact archived
operator names are present in the new staged binary. No runtime tests ran.

| Staged file | Bytes | SHA-256 |
| --- | ---: | --- |
| `libp2p_inference.so` | 7979624 | `19dc50f57beeecda6810cdc8d4e05ceae2338c5080b9089dac0ae35d8fa30024` |
| `model.pte` | 468633472 | `07786b553d9661d36431426d06c268f385d453314f6722ca79f66c7e79653b48` |
| `tokenizer.json` | 11422654 | `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4` |

A constrained-storage attempt first removed too many objects: the package's
`lib/objects-Release/` contains 84 installed XNNPACK objects that its CMake
exports require. Rebuilt those exact source targets, ran the original
install again, and retained every installed object. A later payload-copy
attempt hit ENOSPC; removing only unused host test/packaging executables
and the failed scratch staging output left enough space for a clean copy.
For future builds budget the installed package, source payload **and**
a verified staging copy; do not prune installed objects.

The staged `libc++_shared.so` is byte-identical to the verified NDK file.
The notices inventory covers 18 components
and 46 files; its SHA-256 is `3d97e5aa822512054982383cb5ec6d70aecce85429d6c6d66c479df0338e2ed6`.
The exact signed/delivered application is still unbuilt. This result proves
build inputs, not model load, inference quality or execution on Android.

## APK gate

The [Android Gradle Plugin 8.9 compatibility table](https://developer.android.com/build/releases/agp-8-9-0-release-notes#compatibility)
matches the checked-in AGP 8.9.0, Gradle 8.11.1, API 35 and NDK r27 and
specifies Build Tools 35.0.0. The official SDK metadata
`repository2-1.xml` identifies the Linux archive as
`build-tools_r35_linux.zip`, 61,958,799 bytes, SHA-1
`2cfaa0bbb2336e9ec18ed3ecea84fa2e2af607bc`, under
`android-sdk-license`. This is not the previously approved Windows archive
and is not part of the Linux NDK approval. No Build Tools download or new
terms acceptance was performed. APK and actual device/LAN validation remain
separate.
