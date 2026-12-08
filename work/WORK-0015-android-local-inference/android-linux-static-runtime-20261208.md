# Linux host build of the Android ExecuTorch static package (2026-12-08)

WORK-0015, run `goal-android-linux-static-runtime-20261208`, source parent
`46540797e27eabbc28d8bdd439d655fc8f0bad5d`. This is the real upstream
static CMake install consumed by the product adapter, not the G106 standalone
lab probe. No APK, Android execution, model output or release review.

## Inputs and procedure

- Recovered the authorized official NDK r27 `27.0.12077973` Linux archive,
  verified its 663,957,918 bytes and both release digests with the project
  verifier, and extracted the fresh toolchain. No other Android SDK package
  or terms action. The prior cloud temp build was not retained.
- Staged native CMake 3.31.6 (actual ELF SHA-256
  `57452fa01ed0f69552c06d3e25edd0d9375347b982dfb709393526cb45396d6b`).
  Built [Ninja v1.12.1](https://github.com/ninja-build/ninja/releases/tag/v1.12.1)
  from tag commit `2daa09ba270b0a43e1929d29b073348aa985dfaa` with GCC 14.2
  and observed `ninja --version` 1.12.1; ELF 365,064 bytes SHA-256
  `b225eefe035a4a9d5e88d54c6486aa0ecb73ceb80a29657f6591175a39528825`.
- At ExecuTorch `3b60683923245cf472b7323426920e15623ba361`, initialized
  required gitlinks and checked revision/working tree before building.
  Native Linux `flatcc` 0.6.2 from gitlink
  `896db54787e8b730a6be482c69324751f3f5f117`: ELF 390,072 bytes SHA-256
  `e890f4172477788f16ec99b2580a310e1d156f2c008f0e9eb4af7cb06a6e3423`.
  Existing verified host `flatc` from the pinned export environment and
  checked KleidiAI ZIP are separate inputs. No Android codegen tool is
  executed on the host.
- The [Linux build script](../../tools/build_linux_android_static_runtime.sh)
  checks exact staged pins, demands a new install location, and runs upstream
  CMake/Ninja with the official NDK toolchain, shared libc++, Android PAL,
  XNNPACK/KleidiAI, optimized/fallback, quantized and LLM kernels, and the
  actual data-loader/tensor/module/LLM-runner extensions. Host CMake and Ninja
  are explicit staged tools. It has no SDK fetch or license command and
  disables CMake FetchContent fetching for the pinned configuration.

```sh
P2P_BUILD_JOBS=10 bash tools/build_linux_android_static_runtime.sh \
  "$ET_SOURCE" "$NEW_INSTALL" "$FULL_NDK" "$HOST_TOOLS" "$EXPORT_VENV" "$KLEIDIAI_ZIP"
```

For app preparation the conventional new output is
`.artifacts/native/android-1.5.1-linux-x86_64`. Keep the build tree in that
location as well as installed CMake exports: the target gflags config is
under its `third-party/gflags` subdirectory. The later app link must resolve
the actual Android target paths and retain registration constructors, not
just locate a CMake file.

## Observed install and real JNI link

- Upstream configure and `install` finished (2,271 Ninja steps, 1,260
  install-manifest entries). Actual ExecuTorch and tokenizer CMake package
  configs exist in the install, with gflags config and build-tree archive.
  LLVM readelf found only AArch64 objects in each of the ten checked
  archives: ExecuTorch/core (3/24), optimized/quantized registry (1/1),
  LLM custom ops (7), XNNPACK backend (9), KleidiAI (329), LLM runner (7),
  tokenizers (14), and gflags (3). This inventory is not an exhaustive
  check of all installed files.
- Configured the real `native/executorch-adapter` directly against this
  package. The execuTorch/gflags/tokenizer configs and link inputs resolved
  to the staged Android build prefix. Explicitly set `ANDROID_STL=c++_shared`
  and the tokenizer CMake package directory for this direct consumer check.
  This was **not** the complete `tools/build_android.py` run.
- Built the real unchanged app `p2p_inference` JNI target. The output is a
  stripped AArch64 Android API 26 library (7,981,032 bytes), SHA-256
  `4384fda7099bff4c371c45ed4dd2f054cc9e82ce51eb040644158ac9168abe5e`.
  Adding only the link-map flag and relinking the same objects left the
  binary byte-identical. Both app JNI exports exist; the binary depends
  on `liblog.so`, `libm.so`, `libc++_shared.so`, `libdl.so`, `libc.so`;
  no RPATH/RUNPATH.
- The [archived Qwen operator inventory](android-archived-qwen-operator-inventory-20261208.md)
  supplied names only: all 13 exact NUL-delimited names are present and all
  five mapped XNNPACK node APIs have definitions in the consumer link map.
  The same map retained primitive (1), optimized/fallback (1), quantized (1),
  LLM custom (5), and XNNPACK (1) registration inputs in `.init_array`.
  The regex lookahead initializer and upstream llama runner factory were
  retained too. This is native/static evidence, not actual registration
  initialization, delegate dispatch, device compatibility or numerical parity.
- Usage error, an existing install location and a same-size mutated KleidiAI
  ZIP all returned exit 2. The corrupt ZIP produced no output directory.
  `bash -n` passed. No APK, model load, or device operation was attempted.

Next: align the production wrapper's STL and package discovery with the
validated direct consumer configuration. The NDK default when omitted is
`c++_static`, unlike this successful direct `c++_shared` link. Stage the
exact model/license inputs and retained dependency notices, pin remaining
Linux SDK/Gradle prerequisites within approved scope, then verify the real
APK and device tests separately. The transient cloud build consumed about
1.7 GiB for the static package/build tree, excluding the 2.05 GB unpacked NDK.
Do not assume it persists between wakes.
