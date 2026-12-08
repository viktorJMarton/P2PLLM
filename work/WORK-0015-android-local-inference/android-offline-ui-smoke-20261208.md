# Physical offline AI tab smoke for the December Linux debug APK

Status: **prepared, not executed**. This optional operator-run check
exercises the delivered app on an explicitly authorized test handset. It
does not exercise the P2P transport, privacy, speed, answer correctness,
rotation, background cancellation or release gates. The [historical A72
evidence](evidence.md) applies to a different APK, not this run.

## Protect the existing app and pin the artifact

Use the owner's delivered 501,491,449-byte arm64 debug APK, package
`org.p2pai.app` version 0.3.0/code 3, not October's 0.3.0 build. Compare
the file SHA-256 and verified signing certificate to the
[packaging receipt](android-linux-debug-product-receipt-20261208.json).
A hash of a downloaded copy does not identify an app already installed.
Record `fresh_install_verified_apk` only if no same-package app was
installed and the verified file was installed in this session;
`installed_apk_bytes_verified` requires independently matching the installed
APK bytes. Otherwise mark the binding unverified. If an earlier
installation or signing conflict is present, do not uninstall, overwrite,
force downgrade, or clear app data for this smoke. Use a separate clean
authorized device instead. An Android profile is not proof of package
isolation. Allow room for the APK and a further roughly 480 MB model
and tokenizer copy, plus Android's installation overhead.

Confirm a physical arm64 handset using API 26 or higher. Mark the A72
family only if the device reports SM-A725F; otherwise use `other` or
`unknown`. After obtaining the APK, enable airplane mode and verify
Wi-Fi, Bluetooth, mobile data and wired network routes are off throughout
the test. Use the AI tab, not the dashboard's persistent local diagnostics.
The AI tab is already local; no provider toggle is needed.

## Fixed sequence and acceptance

1. Cold open the **AI** tab. Type `What color is a ripe tomato? Answer briefly.`
   and tap **Válasz kérése**. Pass if the completion state and any nonblank
   answer are displayed within 180 seconds. This does not grade the answer.
2. Replace the prompt with `Sorolj fel 50 hétköznapi tárgyat, külön sorokban.`.
   Tap **Válasz kérése**, then **Leállítás** during the visible model
   preparation or generation state. Record that phase, not the later
   stopping indicator. Pass if **Megszakítva. Újra kérdezhetsz.** appears
   within 120 seconds of the tap, no answer appears for another five
   seconds and the ask button is enabled. If the run finishes before
   the tap can land, record `not_run` and `not_observed`, not failure.
3. Replace the prompt with `Mi Magyarország fővárosa? Röviden válaszolj.`.
   Pass if a fresh visible nonblank answer is completed within 180 seconds.
4. Force-stop via Android's app info (not clear data, not removing the
   recent task). Reopen while still offline, return to **AI** and verify
   the prompt and answer are empty before typing. Pass only if both are
   empty. Don't interpret absence after merely pressing Back as this check.
5. Type `Name one triangle property in one sentence.` and generate again.
   Pass if a new nonblank answer completes within 180 seconds without
   prior output reappearing.

## Separate G01 greeting verdict

After offline relaunch, run the fixed prompt **Hogy vagy?** once on the same
verified install. Do not retry until it passes. On a completed response within
180 seconds, locally decide whether it is a short, coherent Hungarian reply
to the greeting: a natural brief answer or greeting back, in at most two short
sentences, without unrelated content. Also note whether it exposes
`/no`, `/no_think`, protocol or thought delimiters. Count the largest
number of times any three consecutive normalized words recur (lowercase,
punctuation ignored, overlapping windows counted). Zero is valid for fewer
than three words; count three or greater fails the existing repetition
criterion. If a rating or count is uncertain, use null rather than guessing.
Do not copy the displayed answer into the report.

Record only the template's `greeting_g01` fields. On timeout, crash or runtime
error use `timed_out` or `error` with null answer fields. If not attempted,
use `not_run`, not failure. A pass requires the verified physical/offline
artifact scope and all three passing observations. A successful lifecycle
can coexist with failed G01 and vice versa. Older receipts without this
block remain valid for lifecycle only. This is the one
[original blocking greeting](../WORK-0002-model-accelerator-baseline/quality-review-20261024.md),
not a bilingual quality score. October's result and December's unchanged
model/tokenizer do not establish December behavior.

Record a witnessed crash, error or timeout on a started applicable step
as failed; never fill unobserved steps with guessed outcomes. If exact
installed provenance, supported hardware or offline controls are
unverified, the whole observation remains inconclusive. This is a
bounded manual smoke, not a latency or cancellation benchmark.

Copy the [empty input template](android-offline-ui-smoke-template.json)
to a fresh local file. Fill the published hash/certificate only after
verification. Use only its fixed fields and enums. Do not collect serials,
accounts, IPs, screenshots, logs, or generated answer text.

```sh
python3 tools/check_android_offline_ui_smoke.py observation.json
```

Exit 0 means the supplied fields describe an operator-reported pass,
1 a failed in-scope step, 2 malformed input, and 3 inconclusive. The
checker does not communicate with a device or authenticate reports.
The JSON always keeps `status` (lifecycle) and `greeting_g01_status`
separate. Use the same command with `--require-greeting` when you need
both: exit 0 only for both reported passes, 1 for an observed failure,
2 malformed, and 3 incomplete. The separate LAN summary does not
promote or replace either result; its existing exit codes still cover
only the lifecycle and standalone LAN reports.
Nothing in the template is evidence that a phone was tested.
