# Synthetic separate PTE/PTD loader for Android arm64

WORK-0006. Parent ec81120d6766c486f125ee0e406879aba5390d4e. Run
goal-android-split-smoke-20261206. This is a separate native diagnostic.
It makes no changes to Android JNI, APK contents, production models,
slot installation, writable application data, or on-wire behavior.

The [pinned C++ Module API](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/extension/module/module.h#L93-L111)
takes separate file paths for the graph and external tensor data.
The generic Kotlin Module API in this revision does not expose a PTD path.
The [pinned text-specific Kotlin class](https://github.com/pytorch/executorch/blob/3b60683923245cf472b7323426920e15623ba361/extension/android/executorch_android/src/main/java/org/pytorch/executorch/extension/llm/LlmModule.kt)
does, but requires a text-runner-compatible model, not just an arbitrary
fixed forward graph. This probe uses C++ Module and the original **synthetic**
fixture, not that text-runner API or the mobile app's frozen JNI boundary.

## Fixture, oracle and rejection scope

The generator reemits the exact Linux host fixture and verifies all hashes
against the [frozen host receipt](linux-split-host-control-20261206.json)
before making a staging directory usable. Both variants have the same
1,416-byte graph and distinct 264-byte PTDs. The native harness first checks
text-free, fixed-size, regular files against compiled-in exact bytes. Only
compiled-in verified bytes are then copied into a new private directory
used for Module construction. Missing, changed, or valid-but-wrong PTDs
are rejected before initializing ExecuTorch. This is an exact fixture guard,
not a new user-model authentication protocol.

The independent oracle is y=(2,8)⊙x+d. For x=(1,2), (3,−1), (0,0), A
gives (3,12), (7,−12), (1,−4) and B gives (−1,18), (3,−6), (−3,2).
Integers are exactly representable here. Each process runs all three input
rows via the same loaded forward (including the zero control); A, B and
restored A use separate processes. The launcher prints status only.

## Build and host run

1. Prepare exact pinned ExecuTorch source in a directory named executorch.
   Initialize its json, gflags, flatbuffers, flatcc and FXdiv submodules
   at their gitlink revisions. The CMake entry point verifies all six pins.
2. In the existing pinned Linux export environment, run:

       python -I -B tools/stage_android_split_smoke.py <new-fixture-dir>

3. From this repository configure the stand-alone CMake project. Use
   CMake 3.31.6, the locked export interpreter, and the same v24.3.25 host
   flatc from the pinned ExecuTorch wheel. The following variables denote
   absolute paths in this example:

       cmake -S native/executorch-split-smoke -B "$HOST_BUILD" \
         -DCMAKE_BUILD_TYPE=Release -DEXECUTORCH_SOURCE="$ET_SOURCE" \
         -DFIXTURE_HEADER_DIR="$FIXTURE" -DPYTHON_EXECUTABLE="$EXPORT_PYTHON" \
         -DFLATC_EXECUTABLE="$HOST_FLATC"
       cmake --build "$HOST_BUILD" --target p2p_split_smoke --parallel 4
       python tools/check_native_split_smoke.py \
         --binary "$HOST_BUILD/p2p_split_smoke" --fixture "$FIXTURE" --receipt "$HOST_RECEIPT"

4. For Android, configure a separate build with the same options plus
   P2P_ANDROID_NDK_ROOT set to the existing NDK r27.0.12077973 and
   the CMAKE_TOOLCHAIN_FILE pointed at native/executorch-split-smoke/android-r27.cmake.
   This isolated recipe uses NDK AArch64 API-26 Clang and its Bionic sysroot
   through the compiler wrappers, not the live JNI packaging workflow.
   Inspect the emitted ELF and record its digest before device staging.

## Physical handset gate

The [explicit ADB runner](android-split-device-runner-20261206.md) automates
this exact fixture/check sequence. Its host-side verification is not a device result.

On a verified, authorized arm64 device, copy the cross-built executable
and only the four fixture files into a fresh private writable executable
test directory. While offline, reproduce separate calls for a/valid,
b/valid, a/valid, then the wrong-valid, corrupt and missing cases; capture
exit code/status only. Remove that test directory afterward. The files are
public synthetic data with no phone profile, prompt, or personal adapter.
Capture device/OS/ABI and exact binary/fixture digests. Cross-compiling,
ELF inspection and host execution cannot satisfy this step. This also does
not test rollback across app/cache restarts, actual Qwen adapter loading,
measured generation speed, or independent-device P2P.

## Observed: Linux native plus Android-target user-mode emulation

The pinned sources produced Linux x86_64, Android AArch64 API-26/Bionic
PIE, and an Android-target static AArch64 lab pair. ELF inspection
confirmed the normal Android probe's /system/bin/linker64 and four
expected system libraries, without a separate C++ runtime. A second
fixture generation produced identical files, header and receipt.

Host C++ passed A/B/A with three exact cases per fresh process and all
five rejection cases. The separate AArch64/Bionic static binary passed
the same matrix twice under Debian QEMU user mode with byte-identical
receipts. Static Bionic first refused an 8-byte TLS alignment; the
emulation-only target fixes its ELF TLS alignment at 64 bytes.
The regular dynamic handset target is unchanged. QEMU user mode uses
the Linux host kernel and is **not** an Android system or a device lab.

For emulation only, configure the same cross build with
P2P_BIONIC_USER_EMULATION=ON and build p2p_split_smoke_static. Then use
check_native_split_smoke.py with --aarch64-user-emulator pointed at
qemu-aarch64. The observed QEMU came from the Debian 13 qemu-user package
1:10.0.13+ds-0+deb13u1, checked against APT's signed package metadata.
See the [aggregate receipt](android-split-native-smoke-20261206.json).

No physical handset, Android OS, Qwen graph, Android JNI, remote peer,
cache lifecycle, activation transaction, or user adapter was exercised.
