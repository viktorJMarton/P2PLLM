# Fixed loader resolution for the Linux MASCOT lab candidate

WORK-0003 iteration 82, run `goal-mascot-party-loader-20261208`.
Parent `cd832eb2c2f25a574def597baacb40b2821d988a`.
This checks the Linux process image needed before the
[synthetic experiment](experiment-plan.md). It does not enter the
application's main function, start a party or check privacy.

Build or restore the exact lab candidate and its sibling `libSPDZ.so`,
and stage the locked [Debian packages](mascot-native-staged-packages-20261207.json).
Keep the candidate in a fresh private directory. Specify the measured
digests of both approved built inputs rather than inferring the files
from their names. The checker separately verifies the three package-supplied
Sodium/Boost objects and the canonical objects in the
[observed host dependency lock](mascot-loader-host-20261208.json).

```sh
python3 tools/check_mascot_party_loader.py PRIVATE/mascot-party.x STAGED_LIB_DIR EXECUTABLE_SHA256 LIBSPDZ_SHA256
python3 -m unittest discover -s tests -p test_check_mascot_party_loader.py -v
```

The checker invokes the pinned host loader in `--list` mode with a minimal
environment, the cache disabled, and only the candidate/staged directories
as extra search inputs. It compares all listed names, canonical locations
and hashes, not ASLR addresses. This does not claim that normal invocation
will resolve the same files or that a later library update is allowed. It
also does not attest library code, runtime plugins, system calls or a
complete portable deployment. A new approved lab image needs an explicit
new observation/lock, not relaxed matching.

## Observed result

The prior disposable compiled files were not present in this run. Rebuilt
from the same selected pins in a new scratch layout, finishing the
68-compile core stage before the six-compile final stage. Both Make
traces passed the [recipe checker](../../tools/check_mascot_party_make_trace.py);
each stage linked its named output and no fallback acquisition was traced.
The rebuilt ELF hashes differ from the prior path-bound build; this is
not a byte-for-byte reproduction claim for the previous location.

| Rebuilt candidate | SHA-256 |
| --- | --- |
| `mascot-party.x` | `b25dba741f08530dd0b0a8861607e2d57ccbab03f5cc67dbb649f4191ed5b8fa` |
| `libSPDZ.so` | `d5345a97f2f92f8f472b2d12bbc57b2ff2f7da165ab168f5f6e4c57d631a1e86` |

A relocated private copy resolved 17 files: the matching sibling,
three staged package objects and 13 host objects, including the glibc
loader and compression dependencies introduced by Boost iostreams.
The loader check under the socket guard exited zero twice. A missing
staged Sodium and a one-byte mutation to the sibling library each
exited 2. Two focused parser tests covered missing, duplicate,
unexpected and alternate-path entries and changed bytes.
No party program, secret input, key generation, runtime MAC check or
two-party experiment was executed. Before Stage B, freeze the field,
OT/MAC settings, fresh preprocessing and role/authentication setup.
