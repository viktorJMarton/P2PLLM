# WORK-0006: Explicit Android-device runner for the synthetic sidecar probe

Run `goal-android-split-device-runner-20261206`. Base `0bcf45315dd67536f756cf58c0c01695f785b6e1`.
Status: checked host-side staging only. No Android execution, independent review
or release acceptance in this iteration.

## Check the exact bundle without a connected device

```text
python tools/check_android_split_device.py --verify-bundle-only --bundle PATH --receipt NEW_HOST_RECEIPT.json
```

This mutually exclusive mode hashes and stages all five pinned files on the
host. It does not look up or invoke ADB, execute an artifact, or produce a
device receipt. Scope is `host_bundle_verification_only`. The real runner
still copies and hashes the inputs independently. A host receipt is not
approval to connect to a device, APK installation, or Android evidence.

On pinned Linux host, the actual staged bundle passed this CLI with a
nonexistent `--adb` path. A separate copy with one bit changed in sidecar B
at the same size exited 1 without a receipt. The focused runner suite ran
15 checks (including three new host CLI cases), exit 0.
[Host receipt](android-split-host-staging-20261206.json). No real
device, app, or model was executed.

## Run on an authorized test target

Use [Android Platform Tools](https://developer.android.com/tools/adb)
with an already authorized target; select the test device explicitly using
`adb devices`. Use a device on which the shell may execute from
`/data/local/tmp`; a hosted device policy can disallow this. Do not disable
SELinux, root a device, change security settings or install an APK for this probe.

From the [previous pinned build](android-split-native-smoke-20261206.md),
stage precisely its **dynamic** Android arm64/API26 `p2p_split_smoke`,
`toy.pte`, `adapter-a.ptd`, `adapter-b.ptd` and `corrupt.ptd` in a new
local folder. The emulator-only static binary and Linux binary are different
and will be rejected. A differently built Android binary also stops until
its provenance is reviewed; no digest override.

```text
python tools/check_android_split_device.py --serial SERIAL --bundle PATH --receipt NEW_RECEIPT.json
```

The runner requires the shell to return a sentinel exit 37 via
[ADB shell v2](https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/docs/user/adb.1.md)
before it stages anything on the device. All files are hashed locally before
any ADB invocation, then transferred to
a randomly named mode-700 shell test directory, and rehashed by the target.
Only exact files are accepted. Each success runs a fresh process with a
three-input oracle; A, B and reopened A must all pass, then five wrong-valid,
corrupt and missing cases must return the distinct exit/marker. The driver
fails if it observes leftover verified files or cleanup reports failure.
It neither connects nor scans for devices; it addresses the explicit serial
only. A disconnected target can prevent cleanup; use the owner's test
environment to check the leftover run-specific directory if needed. No user
dataset, peers, app data, logs, serial, addresses or model prompts are
collected. ADB transport is not a test of the P2P network.

On success the receipt is created exclusively. It identifies SDK, whether
emulation was indicated, pinned binary and fixture identities and the eight observations.
A lack of emulation markers is **not** physical-hardware attestation. Keep a
separate verified test target record with non-identifying make/model,
transport, OS and ABI for a hardware claim. An ADB receipt cannot claim
transactional rollback, durability, Qwen quality, app behavior, or Android/Linux
peer interop. Failures before, during or after the check are not receipts.

## What ran in this iteration

- `python -m unittest discover -s tests -p test_android_split_device.py -v`:
  12 checks passed (fake ADB adapter; API, ABI, explicit destination, pinned
  source files, digest, failure marker/return code and cleanup controls).
- The actual Python CLI staged the exact 3,656,048-byte Android dynamic ELF
  with the four pinned fixtures and completed all eight rows using a separate
  local subprocess ADB shim. The shim used real file copies/hashes in an
  isolated temporary directory and deliberately dispatched the previous **Linux
  x86-64** probe, not the Android ELF, for execution. The directory was empty
  afterward. This validates host plumbing and does not create device evidence.
- No accessible ADB target on the cloud computer. No app, network peer,
  Android runtime, personal data or live device touched.

Next evidence: run on a verified authorized API26+ arm64 Android shell, retain
a sanitized target/runtime record and repeats, then test app-owned verified
staging/reopen with actual Qwen and separate process-restart durability.
