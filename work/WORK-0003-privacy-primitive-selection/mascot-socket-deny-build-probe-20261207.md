# Additive socket restrictions for the trusted Linux build probe

WORK-0003, run `goal-mascot-socket-deny-build-20261207`, baseline
`dfef8652afbc7ec57dac451b1fb642b0c9dd3b1f`. The current host would not
start a new network namespace in the earlier probe. Instead, this candidate
adds a narrower unprivileged syscall filter to the existing host controls,
not a replacement for them. It is an opt-in experimental wrapper for
trusted local build tools on native Linux x86-64, not a way to run arbitrary
upstream code or an MPC runtime.

Before executing an absolute tool path, it rejects socket-backed standard
streams, closes all higher inherited descriptors, replaces the environment
with a minimal fixed set, sets no-new-privileges and loads a seccomp filter.
The filter rejects socket creation/use in the covered direct syscalls with
`ENETDOWN`, and includes io_uring and pidfd FD acquisition rejects.
Unsupported syscall architecture is rejected. If setup is unavailable,
the command is not started. The kernel's
[seccomp filter documentation](https://docs.kernel.org/userspace-api/seccomp_filter.html)
describes inheritance across fork/exec and why syscall filtering alone is
not a general sandbox.

```sh
cc -std=c17 -O2 -Wall -Wextra -Werror tools/socket_deny_build.c -o /tmp/socket-deny-build
python3 -m unittest discover -s tests -p test_socket_deny_build.py -v
```

Four real local tests passed under Linux 6.18.64 x86-64. An exec descendant
received `ENETDOWN` for IPv4, IPv6 and Unix socket creation and socketpair;
a synthetic inherited FD/environment marker was absent; socket-backed
stdin stopped the wrapper before child output; a local compiler still made
an ELF object. The sanity command `/usr/bin/true` returned 0 within
the restriction. The compiled wrapper SHA-256 for this build was
`aeff558673e4265f9aa92c9dcfdea4f971231a5a8adfc1014bf89ae6815237ad`.
No external connection, pinned upstream configure or native build was run.
The negative socket probes did not try to connect or bind to any endpoint.

Before attempting the upstream build, review immutable source resolutions
and disable the actual CMake/ExternalProject/Git download and fallback paths.
Record effective configuration and consumed path/ELF closure. Treat an
unexpected retrieval attempt as a failure even if the build goes on.
The filter does not restrict filesystem access, arbitrary IPC, all kernel
surfaces or an outside broker; use only reviewed trusted build inputs with
existing host restrictions, isolated scratch data and an outer time/cleanup
bound. No network namespace, hostile-code containment, product security,
MPC runtime or privacy proof is asserted.
