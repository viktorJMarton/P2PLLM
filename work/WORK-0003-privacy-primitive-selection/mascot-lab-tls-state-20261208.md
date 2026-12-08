# Fresh TLS role state for the synthetic MASCOT lab

WORK-0003 iteration 86, run `goal-mascot-lab-tls-state-20261208`.
Parent `87e1cf88110b36cb26ffa812350e0aac85992188`. This addresses the
offline identity prerequisite from the
[Research and Math handoff](mascot-stage-b-agent-handoff-20261208.md).
It does not approve the candidate, execute a handshake, run a MASCOT
party, supply model data, or infer mutual authentication from a CLI flag.

Use a new private lab path outside the checked-out project. The tool
uses local OpenSSL only and sets up two distinct, short-lived, self-signed
lab certificates with the exact `P0` / `P1` DNS identities. Each
party working directory has a `Player-Data` subdirectory with both
public certificates, their local OpenSSL trust links, and only its
own private key. Keys have mode 0600 and are not linked to the other
directory. No operating-system trust or personal credentials are used.
The tool checks the separate key/certificate match, offline hostname
verification and both client and server purposes using only each role's
trust directory. The receipt contains only the two public certificate
fingerprints and explicit offline scope. No keys or generated states
belong in Git. Dispose of the fresh state after the bounded lab run.
Permissions do not isolate processes that share the same effective UID;
run only in a verified lab environment.

```sh
python3 tools/stage_mascot_lab_tls.py /absolute/private/new-trial
python3 -m unittest discover -s tests -p test_stage_mascot_lab_tls.py -v
```

## Observed

OpenSSL 3.5.9 on Linux x86-64: three focused tests passed under the
existing socket-deny guard. Two successful stages produced distinct
identities; role directories had exact trust inventories and no
peer private key. Additional trust entries, a redirected destination,
and overwriting existing state were rejected. A simulated staging
failure removed the incomplete directory. Test credentials were
ephemeral and removed; no live socket was required for these checks.

The current sandbox exposed only the loopback interface in
`/proc/net/dev` and no IPv4 routes in `/proc/net/route`. Those
snapshots do not attest the complete lifetime or co-residency of the
two future processes. The available `strace` could not trace even
a no-op in this environment (ptrace not permitted); no party was
started and no alternate privileged invocation was attempted.
Before actual execution, independently establish confinement and
an endpoint/TLS observation path for the exact
[loopback-linked candidate](mascot-loopback-party-build-20261208.md).
Then apply the fixed [synthetic Stage B gates](mascot-stage-b-public-w-preflight-20261208.md).
