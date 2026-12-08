# Two separate Android operator checks

WORK-0004, G123, run `goal-android-acceptance-lanes-20261208`, source
parent `1b796ad22ad850094f0ce5b7316c525c020f7c9c`. Both device checks
remain **not run** in this environment.

| Question | Exact artifact and procedure | Evidence limit |
| --- | --- | --- |
| Does the delivered AI tab answer offline, stop and restart on a handset? | [G117 signed APK receipt](../WORK-0015-android-local-inference/android-linux-debug-product-receipt-20261208.json) and [G120 manual procedure and receipt](../WORK-0015-android-local-inference/android-offline-ui-smoke-20261208.md). Reject an unverified installed APK or a signing conflict without uninstalling or clearing data. | UI behavior for this exact offline-only APK. It has no INTERNET permission; the later input-limit source fix is not in this APK. |
| Can an authorized physical Android/Linux pair complete the pinned synthetic LAN exercise? | [G90 artifact staging](noise-marker-v2-local-bundle-20261208.md) and [marker-v2 two-endpoint procedure](noise-marker-v2-pair-20261207.md). Stop at planning until the actual endpoints, interface and selected private LAN are authorized. Expected: known 49/both success, typed unlisted denial with no result, known 49/both success. | Standalone test binaries, not application integration, Internet behavior or private computation. |

Use USB only as an invocation channel for the separately authorized
LAN lab, not as the task's peer route. An emulator can test a virtual
Android configuration. A hosted physical device, if authorized, can
test app execution on that device. Neither substitutes for the
specified physical handset and separately identified Linux endpoint
exchanging on the agreed LAN. Hosted device control or an ADB tunnel
does not demonstrate the peer route. Record neither route addresses,
device serials, peer IDs nor raw transcripts in evidence files.

The [summary tool](../../tools/check_android_acceptance_lanes.py) reads
only the already-defined, bounded sanitized receipt formats. Either
input can be omitted. It keeps missing, invalid, legacy and synthetic
inputs distinct and does not upgrade the other lane. It also preserves
an explicitly unexpected synthetic-lab negative-case result in a
physical operator report, even when the offline app report matches.

```sh
python3 tools/check_android_acceptance_lanes.py \
  --offline-receipt OFFLINE_REPORT --lan-receipt MARKER_V2_REPORT
```

Exit 0 means both **submitted operator report shapes** claim observations
matching their separate criteria. It does not authenticate the reports,
prove that both describe the same handset, authorize an action, or
assert app networking, privacy, independent review or release approval.
Exit 1 is an in-scope observed failure (or unexpected accepted negative),
2 is a malformed input, and 3 is missing/incomplete/synthetic evidence
without a stronger result. No acceptance gate is closed by this wrapper. The optional
canonical G01 rating is shown independently as `offline_greeting_g01`;
it does not change the wrapper's lifecycle/LAN exit codes.
Its seven host unit tests use constructed inputs only.

No device, sockets, install, hosted test service, app accounts or
public release were exercised in this iteration.
