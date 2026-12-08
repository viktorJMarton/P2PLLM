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
Nothing in the template is evidence that a phone was tested.
