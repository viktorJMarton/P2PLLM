# WORK-0006: Host process-exit reference for split artifact activation

Run `goal-android-split-activation-host-20261206` on parent
`30926e9f445aa6c48f055334ed3b5ae10c663e21`. The current Android app
prepares one `model.pte` and tokenizer from APK assets in a no-backup
directory; `LocalInferenceNative.generate` takes those two paths and no
PTD. There is no app-owned composition pointer. This isolated Linux
reference does not change the app, its JNI, or the [planned
contract](../../docs/models/update-lifecycle.md).

The new host lab accepts only the existing pinned synthetic graph and
sidecars A and B. In a trusted private directory, it uses an SQLite
writer transaction to serialize cooperating writers, verifies both
inputs before staging, fsyncs each new file and its containing directory
before committing the SQLite pointer and event together. Existing
immutable destinations must still pass their hashes. Reopen verifies the
active pair and fails closed on damage without silently falling back.
Explicit rollback verifies the previous pair and commits a new event.
Unreferenced immutable bytes are retained; a leftover same-name partial
can be replaced under the writer lock on the next stage. This is a
bounded pre-approved lab; it has no enrollment, evaluation or activation
authority for real candidates.

## Observed

Linux x86_64, CPython 3.12.16, SQLite 3.53.1. Seven focused tests
including four hard subprocess exits ran with a tiny synthetic fixture:
partial retry, post-artifact orphan retry, transaction rollback,
post-commit reopen and explicit rollback, bad candidate, damaged active,
and damaged previous. The workflow profile ran 228 tests, four skipped,
exit 0.

A separate local experiment repeated all four forced-exit boundaries
using the actual pinned `toy.pte` and A/B PTDs from the verified Android
shell bundle; it did **not** load or execute the model. In each row a
fresh process reopened the private store after a child exited 47:

| Boundary | Reopened active | Journal generation | Follow-up |
| --- | --- | ---: | --- |
| Before rename, after file fsync | A | 1 | No pointer change |
| After artifact publication and directory sync | A | 1 | B bytes present, not active |
| After pointer and event statements, before commit | A | 1 | Both DB changes absent |
| After commit, before caller return | B | 2 | Explicit rollback committed A; fresh reopen generation 3 |

```sh
python -m unittest discover -s tests -p test_split_activation_lab.py -v
```

These are process-exit tests, not device, forced-reboot/power-loss, Android
storage/SELinux, or security tests. No concurrent adversary, held-open
inference session or general filesystem reconciliation policy was exercised.
A damaged active artifact needs a separately approved repair path; this
prototype does not silently select a previous artifact. Next stage a
debug-only app-owned runtime proof for the matching loader only after
review of the Android binding; then verify kill/relaunch and explicit
rollback on a named authorized physical device.
