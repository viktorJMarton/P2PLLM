# Check the Android/Linux Noise lab observations without uploading endpoint data

WORK-0004, run `goal-noise-pair-observation-20261207`, baseline
`5b3d10d6a80c253fa8d8bbb423bd932b793577a7`. Follows the
[exact-target plan](noise-android-pair-preflight-20261207.md) and G63-Q6/G66-Q3.
The checker reads one bounded local JSON observation, not Android,
network traffic, endpoint logs or security-service records. It cannot
assert that the data came from hardware or that an operator had permission.

The operator and reviewer keep raw observations on their authorized
devices. Classify them only after checking the exact paired builds,
physical arm64 device class/API and agreed route, then retain a sanitized
record. The record carries exact binary hashes, device class without
serial, four explicit scope and cleanup findings, and three ordered trial
observations. Each trial records fresh session, listener readiness and
pair input, per-end outcomes and exit codes. The
[test fixture](../../tests/test_check_noise_pair_evidence.py) shows the
strict format with fabricated values; never recycle it as an actual
receipt. Unexpected keys, raw addresses, serials, peer IDs or free-form
logs do not belong in this input.

## Interpretation for the first authorized trial

Keep the same authorized Android/Linux pair, interface and port. Use
fresh identities for each trial, verify the expected IDs out of band
and bracket one unlisted-client test with two trusted trials. Each
positive must have the phone's `SQUARE_OK 49` and Linux `SERVED`, both
exit zero. For the unlisted trial, require that pairing and listener
readiness were observed, both commands exited without success, no
synthetic result was returned, and the Linux evidence specifically
attributes denial to the unlisted peer. Departure from the pinned
digests is out of this observation version.

Do not infer `explicit_unlisted_identity_denial` from absence of a result,
a connection close or a timeout. The currently pinned lab releases only
the positive `SERVED` marker on the server; this iteration did not add
a structured denial event to the native binary. If separate evidence
cannot establish that exact reason on the agreed pair, classify the
negative as inconclusive. An explicit production-safe diagnostic, if
needed, is a separate build/review with new hashes. Do not mix it with
an earlier build identity. A matching report from this checker is
operator-reported criteria only, not hardware attestation, product
interop or private compute evidence.

```sh
python3 tools/check_noise_pair_evidence.py LOCAL_SANITIZED_OBSERVATION.json
python3 -m unittest discover -s tests -p test_check_noise_pair_evidence.py -v
```

Five focused tests passed on Linux Python 3.12.16. CLI exited 0 on a
complete labeled synthetic fixture; changing the negative to timeouts
returned 1 and `inconclusive_negative_cause`. No ADB, listener, external
endpoint, physical handset or independently reviewed result.

The separate [marker-v2 pair](noise-marker-v2-pair-20261207.md) now supports
a typed local denial observation. The legacy schema stays readable, but
an operator report cannot pass the typed-denial gate with those old
binary identities. The schema-1 synthetic fixture still tests the former
input shape without making any hardware claim.
