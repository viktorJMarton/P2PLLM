# WORK-0003 synthetic MASCOT lab networking

Run: `goal-mascot-loopback-lab-20261208` on P2PLLM
`975499f6b53d0eb33d7eca61634a604a4a926a26`. Scope: a local-only candidate
for the exact [Stage B fixture](mascot-stage-b-public-w-preflight-20261208.md),
not normal networking or a privacy registry proposal.

The provisionally audited MP-SPDZ `113c4e47dd94bca9ecab029d2f0abe649bea5c52`
paths are `ServerSocket` (rendezvous, party, inherited external-client listener)
and `set_up_client_socket` (setup, peer, self and external-client dialing).
The standalone BMR networking implementation is separate, not modified here.
The MP-SPDZ party self path already uses the literal `127.0.0.1`; use that
same literal in the eventual two-entry IP file. Do not rely on DNS, a wildcard,
or changing the destination alone. The local lab rejects nonliteral names
before resolver entry and uses `AI_NUMERICHOST` for the one admitted literal.
This does not isolate other local users, stop other network-capable code, or
substitute for observing the actual whole-party topology.

## Observed

Pinned Debian Sodium development headers in
[the package list](mascot-native-staged-packages-20261207.json) checked before
extraction. Debian 13 x86-64, GCC 14.2.0. The untouched checkout remained
clean. The staging command created exactly these two replacements out of tree:

- `ServerSocket.cpp`: SHA-256 `499fd6c996e5ae3f507cef374f3920b12ecafc92f009d5795f9180e357fdc575`.
- `sockets.cpp`: SHA-256 `c0f186edca9ebfc3661a13237c91453ae05b87031f942479c3470239c0caf79c`.

Initial out-of-tree compilation lacked the upstream Networking include
directory; adding it allowed both objects to compile (exit 0).
Object SHA-256: `35db38d950c6cef72efe271f6e49d964ddda787684a87df162070e90e59ab93e`
and `65ab08ee5aafc0b2801ff5ae83ec51c5044c7d3e02f954e0a5cab70e34435686`,
respectively. Reproduce in a disposable directory with `MP` the pinned
upstream checkout, `HEADERS` the extracted `usr/include`, and `LAB` an
absolute non-existing path:

```sh
python3 tools/stage_mascot_loopback_lab.py "$MP" "$LAB"
for n in ServerSocket sockets; do
  g++ -std=c++17 -O1 -fPIC -I"$MP" -I"$MP/Networking" -I"$HEADERS" \
      -c "$LAB/Networking/$n.cpp" -o "$LAB/$n.o" || exit
done
g++ -std=c++17 -O1 -ffunction-sections -fdata-sections -I"$MP" -I"$HEADERS" \
    tests/mascot_loopback_socket_probe.cpp "$LAB/ServerSocket.o" "$LAB/sockets.o" \
    "$MP/Tools/Signal.cpp" "$MP/Tools/time-func.cpp" \
    -Wl,--gc-sections,--wrap=bind,--wrap=connect,--wrap=getaddrinfo -pthread -lgmp \
    -o "$LAB/socket-probe"
timeout 10 "$LAB/socket-probe"
```

Probe exited 0: a real IPv4 bind on a kernel-assigned port, kernel
`getsockname` confirmed loopback, and one real local connection. Aliased,
nonlocal and empty destinations were rejected before resolution; the harness
wrappers forward only valid loopback calls to the OS and would abort on an
unexpected bind, connect or resolver argument. Harness substitutes non-network
plumbing and does not start the accept thread or execute protocol messages.
Three staging tests passed (exact transformation and no-overwrite, revision /
digest denial, symlink / in-tree denial).

## Next gate

Integrate just the two reviewed sources into a fresh pinned party build and
verify the complete binary, dynamic inputs and observed endpoints. Before
launch, keep traffic confined by the environment and prove the exact parties,
TLS and numeric IP plan; avoid running alongside untrusted local processes.
Only then run the public synthetic Stage B command with fresh trial state and
record both exit statuses, P0 output digest, P1 output absence, time and memory.
The patched party has not linked or run. No Android/peer interop, MASCOT result,
qualified security review, or app privacy claim.
