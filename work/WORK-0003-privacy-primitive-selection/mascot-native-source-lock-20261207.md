# Recursive source lock for the MP-SPDZ Stage B candidate

WORK-0003, run `goal-mascot-recursive-source-20261207`, baseline
`7406867f441f2062f6f99564f514a7be9c57c0b8`. This applies G60-Q3
after the [compile-only probe](mascot-compile-probe-20261206.md). The detached
[upstream v0.4.4 commit](https://github.com/data61/MP-SPDZ/tree/113c4e47dd94bca9ecab029d2f0abe649bea5c52)
and all 17 Gitlink **paths** were populated and verified in a pristine Linux
scratch checkout. Eight are direct paths; nine are nested. Repeated commits at
distinct Gitlink paths stay as separate entries. For example, the two
`cryptoTools` projects pin different trees; both pin their own nested
SIMDe/munit and sse2neon paths. Nested sse2neon differs from the direct pin.
The [lock](mascot-native-source-lock-20261207.json) binds individual commit and
tree IDs; it is not a signature, license decision or native binary lock.

```sh
python3 -B tools/check_mascot_source_tree.py /path/to/pristine/pinned/mp-spdz
python3 -m unittest discover -s tests -p test_check_mascot_source_tree.py -v
```

The check follows Git object Gitlinks, not branches or mutable config URLs.
It verifies the reviewed lock against an already populated local checkout;
it does not fetch, build or execute upstream programs. It rejects missing,
wrong, redirected or Git-reported dirty checkouts, including ignored files.
This is a provenance preflight for a trusted scratch repository, not a
sandbox or an auditor of a malicious Git implementation. Four focused
tests passed. The pinned checkout passed the real CLI check on Linux
x86-64, Python 3.12.16 and Git 2.56.1; a deliberately added local file in a
deep dependency was rejected with exit 2 and no positive receipt.

## Next gate, not implemented here

Freeze the build machine, toolchain, flags and actual consumed dependencies.
Check the build recipes for download fallbacks before running them; detached
Gitlink closure does not lock build-time downloads, vendored libraries,
system headers or the eventual ELF loader and transitive shared objects.
Require a clean build with no unpinned network retrieval, explicit underlying
backend and security switches, record artifact/linkage hashes, and attempt a
clean rebuild. The actual field, fresh approved preprocessing, authenticated
roles, verified owner-only result, integrity abort, precision, performance
and qualified review all remain separate. No VM, peer, private data,
profile selection or release occurred.
