# Recovered the exact Android offline model inputs from the archived APK

WORK-0015, iteration 101, run `goal-android-archive-input-recovery-20261208`.
Parent `f9dca07baed25eead01513cdf79e4c1e4227f642`. The current Android app
configuration still pins the model and tokenizer measured for the historical
0.3.0 app. Neither exact model payload nor an equivalent export was available
in the current cloud tool cache when this work started. The historic archive
is identified in [delivery.json](delivery.json).

The single-file connector read was rejected by the 256 MiB transfer limit.
The six original Drive parts were downloaded in order without changing their
sharing or uploading anything. The resulting 509885353-byte APK matched the
historical SHA-256
`f91a77d23774228a48b3f827fce536297b3d3bae3aba843e9118270091ee6a19`.
No APK or raw asset was added to source control.

```sh
python3 tools/recover_archived_android_assets.py EXACT-ARCHIVED.apk NEW-output-dir
```

The command verifies the whole archive before opening its ZIP index. It reads
only the two exact-name, stored assets, checking length and SHA-256 against
both historical constants and the current repository model manifest. It never
extracts APK code, libraries, permissions or any other members. It writes the
verified files into a new local directory and removes that attempt's output on
failure. The [observed receipt](archived-model-input-recovery-20261208.json)
records exact model and tokenizer bytes/digests; separate SHA-256 verification
of both output files agreed. Six host tests cover success, archived identity,
duplicate/missing/compressed members, hash failure cleanup and no overwrite.

These are recovered **build inputs**, not a new APK, model quality improvement,
device run, or source license change. Use them at the manifest's relative paths
in a later fresh checkout, along with the already approved pinned notices and a
fresh native build. No old JNI library was copied. The cloud has the recovered
pair in its private tool cache; the current Android APK and LAN gates remain
open. Do not treat static archive inspection as runtime acceptance.
