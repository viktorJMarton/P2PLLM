# Exact-target preflight for the Android/Linux Noise square

WORK-0004, run `goal-noise-pair-plan-20261207`, baseline `77646c646c0ced866a1c32db4eeb3792dae76c0e`.
This implements G60-Q2 without adding a discovery, network or installation
path to the lab. Only public synthetic input 7 is in scope. Use a dedicated,
mutually authorized handset and Linux host on the same private subnet.

## Before running anything

Use the Android arm64/API 26 lab binary from the
[bounded square revision](https://github.com/viktorJMarton/P2PLLM/commit/b73c044ba18575dc11bd0cbad20dca57bac0f9fe),
not the earlier ping or square binary. Build the locked Linux release probe
from that revision on the intended host or use the exact matched build from
a trusted source. Pin its SHA-256 from the approved lab build, not from an
unverified download. On the intended Linux host, record the intended interface
locally with `ip -j -4 addr show dev INTERFACE > interface.json`. On the
already-selected USB phone, verify observed model, `ro.product.cpu.abi` and
`ro.build.version.sdk` with `adb -s SERIAL shell getprop PROPERTY`, and read
the actual Wi-Fi IP on the phone. Do not copy these values to GitHub. Verify
authorization through an existing trusted channel; RFC1918 is not an
authorization or a firewall. Do not open router/firewall rules to the public.

Supply those explicit local observations and files to:
```text
python3 tools/plan_noise_android_pair.py --interface INTERFACE --interface-snapshot interface.json --linux-address HOST_IPV4 --android-address PHONE_IPV4 --port UNPRIVILEGED_PORT --android-serial SERIAL --android-abi arm64-v8a --android-api DEVICE_API --android-binary ARM64_BINARY --linux-binary LINUX_BINARY --linux-sha256 APPROVED_LINUX_SHA
```
The JSON plan contains local routing metadata; do not share or commit it.
Any error means stop and correct the intended inputs, not pick another
nearby device. The snapshot is a consistency check, not a live route,
listening-port, device-attestation or reachability check. Use freshly
captured inputs. Recheck the binary paths and digests before running.

## Operator-controlled run and separate acceptance

1. Confirm the plan's dedicated phone file does not exist on the selected
   handset (distinguish "no such file" from a device/permission error).
   Do not overwrite or remove any pre-existing file. Push the exact binary,
   verify its SHA-256 on-device and mark it executable only for the owner.
2. Run the Linux listener in its own local terminal and start the Android
   client via the displayed explicit USB command in another. Exchange only
   their fresh public PeerIds over the trusted channel; paste Android's exact
   verified ID into Linux stdin, wait for `READY` with the exact planned
   address, then paste Linux's verified ID, one space and that address into
   Android stdin. The 512-byte pairing line cap includes the line ending.
   The 30 s server and 8 s client limits start after pairing. The sample
   Linux command has a 60 s outer timeout; before pairing, abort the Android
   shell manually if blocked and verify that no lab process is left.
3. Accept the positive run only with concurrent terminal evidence:
   Android `SQUARE_OK 49` and exit 0; Linux `SERVED` and exit 0. For the
   negative run, start fresh processes and pin a different, operator-owned
   public ID on Linux while the selected Android client attempts this same
   lab job. Require the handset not to produce `SQUARE_OK` and the Linux
   listener not to produce `SERVED`. Corroborate that the two intended
   processes reached pairing and use a successful matched run on the same
   network; a timeout alone is not proof of an identity rejection.
4. The operators retain the two-endpoint observations/exit codes, build
   digests, device class/ABI/API and cleanup outcome, omitting raw addresses,
   serials and PeerIds from shared evidence. End only these lab processes and
   remove only the file created by this run, using the explicit serial.
   Do not use global adb changes. No app, real data or unaudited compute.

## Verification to date

Five Python regressions cover explicit serial/command quoting, exact binary
digests, executable selection, interface/subnet restrictions, and API/ABI
checks. A local command plan is neither authorization nor a device result.
No ADB, listener, remote endpoint or network scan was run in this iteration.
Actual corroborated Android/Linux positive and negative runs, product
integration and independent review remain open.

The exact lab subtree (`716a16b7a3dac8aa8e6a8ba913bebb8b1a885b31`)
matched the pinned revision before any documentation edits. Rust 1.88.0
offline locked release builds succeeded on Linux x86-64 and for Android
arm64 (NDK 27.0.12077973, API 26). Android linkage and the previously recorded
SHA-256 matched again:

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Android ARM64 | 3,751,472 | `1a2c799b6d8a118cae74c40152795d7d3efcd83abe0d4f77decf9cd8a0514fda` |
| Observed Linux x86-64 build | 5,408,344 | `ed52547952a7a8963af902265c95752478eb09cf39134e6899719e180e4047c2` |

Both binaries were rechecked after staging locally. With those exact bytes
and a synthetic interface snapshot/serial, the command-line planner returned
a plan (exit 0); changing only the phone address to a different subnet
returned exit 2 with no plan. No commands from either plan were executed.
