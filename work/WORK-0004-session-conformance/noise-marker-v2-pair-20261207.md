# Exact marker-capable pair for the authorized device trial

WORK-0004, run `goal-noise-marker-v2-pair-20261207`, iteration 71.
Both binaries are from `ecf1013bcf536fb98eb15b938c9b408216a4a713`,
the revision with the [typed marker](noise-local-denial-marker-20261207.md).
These new pins do not change the legacy artifacts or imply their acceptance.

| Endpoint | Build | SHA-256 |
| --- | --- | --- |
| Linux listener | Rust 1.88.0, locked offline release, x86-64 | `5a014e3b62f5f71f81dc01a52da5a54e3b3c2c0ee1723158ef2147f174d0b847` |
| Android client | NDK 27.0.12077973, arm64, API 26, pinned script | `1087dd223a61130b5d0fa7c1f7872feabade4d64c6262614254cba121a4cdcd3` |

Start from the [selected-pair preflight](noise-android-pair-preflight-20261207.md).
Add `--pair-profile marker-v2` and supply the Linux SHA-256 above. The
planner verifies both files and uses a separate unused phone staging path
`/data/local/tmp/p2pllm-square-ecf1013`. Recheck the phone digest after
staging. If compiled on a different host/toolchain, treat a digest mismatch
as an unknown binary; do not override the pin. This plan only prints
commands; no endpoint detection, connection or event capture is performed.

On authorized physical devices only, run the three existing observations
in order: known, one deliberate unlisted client, known. Keep the same
two devices, selected route and port, but use fresh identities for
each observation. In the negative fixture, the phone pins the correct
listener; the listener pins an undialed fresh preverified lab identity,
not the actual phone identity used for that attempt. Start only one
unlisted client on the agreed isolated route to support attributing the
typed marker to the intended attempt. Collect the local Linux
`UNLISTED_IDENTITY_DENIED` line and verify there was no `SERVED`, no
client result and both exits were nonzero. The listener may reach its
bounded timeout after it has emitted the typed marker; a timeout alone
on either endpoint is not identity-specific evidence.

Use `schema_version: 2` in the sanitized observation object and the two
new hashes and revision. The remaining fields follow the original
[receipt shape](noise-android-pair-observation-20261207.md). Retain raw
IDs, serials, addresses and transcripts only on the authorized endpoints.
The checker rejects cross-version mixes. Any schema-1 operator report
that would otherwise match the strong gate now remains
`inconclusive_legacy_denial_unavailable`; an unexpectedly successful
negative is still flagged. The checker validates reported conditions
only, not provenance, device existence or privacy.

## Observed local verification

Fresh offline checkout at the recorded revision and the same absolute build
path as iteration 70; both release rebuilds exited 0 and matched the table
byte-for-byte (hash comparison). With the real rebuilt binaries and a
fabricated interface snapshot and serial, the marker-v2 planner exited 0,
printed only the local plan, and rejected one appended byte on the Android
file (exit 2, no plan). No emitted command was executed. The observation
CLI passed a labeled V2 synthetic fixture (exit 0) and returned the expected
legacy-inconclusive classification (exit 1) for a fabricated V1 operator-shape
record. Thirteen focused Python tests passed. These were local evidence and
command-planning checks, not device execution or independent review.
## Optional Linux route consistency check (iteration 75)

On the selected Linux host, run the following as the same user and in the
same network namespace as the listener, using the exact addresses from the
plan. This is a local kernel route lookup, not a ping or discovery.

```sh
ip -j -4 route get PHONE_IPV4 from HOST_IPV4 > linux-route.json
```

Continue only if the lookup succeeds, and add
`--linux-route-snapshot linux-route.json` to the planner. The planner requires
one direct unicast route for the exact destination, source and interface;
VPN/interface changes, gateways and explicit alternate nexthops are rejected.
Keep the raw file local. Older commands without a snapshot still work and the
plan explicitly says `not_provided`. Even `snapshot_consistent` says nothing
about the Android route, actual TCP delivery, device presence, or later
routing changes. The observation receipt and acceptance thresholds are unchanged.

Run `goal-noise-linux-route-20261207`, baseline `7005424`: route JSON fields
cross-checked against [iproute2 v6.15.0 source](https://github.com/iproute2/iproute2/blob/v6.15.0/ip/iproute.c).
Eight focused Python tests passed on Linux with synthetic snapshots. A local
read-only loopback lookup could not open a netlink socket in the execution
environment; no live route, ADB, listener or physical test was executed.

For local transfer of the exact host and handset artifacts, see the
[marker-v2 ZIP staging command](noise-marker-v2-local-bundle-20261208.md).
This packages the pins without touching either endpoint.
