# WORK-0002: Repeatable host answer-quality pilot

Run: repeatable-pilot-20261205. Baseline: `bd9ea2bab900d2cbd30467da1c1a2f00715d2fce`.
Role: testing; persona: Skeptical behavior-focused verification engineer.
Scope: REQ-001/REQ-010 verification tooling only. The runtime, Android app,
model artifacts, 13 existing cases, prompts and qualitative criteria are unchanged.
This is not a new quality, device, model export, or release acceptance result.

The earlier strict seed comparison covered only G01. The public pilot now takes
an explicit seed (0 by default), applies it before model loading, and records the
seed and runtime pins. The comparator requires two complete strict-load receipts
with the same fixture, tools, checkpoint and runtime versions. It reports model
fingerprint differences and case-level input/generated token, answer digest,
stop reason, flag and predicate differences, without printing report payloads.
A repeatable bad answer is still bad; human evaluation and the G01 gate stay open.

## Run on the existing pinned Windows workstation

From the repository root with its verified Qwen artifacts and pinned Python venv,
choose fresh output directories. Run consecutively on the same host:

```powershell
python tools/quality_reference.py --pilot --seed 0 --output .artifacts/device/WORK-0002/pilot-seed0
python tools/quality_reference.py --pilot --seed 1 --output .artifacts/device/WORK-0002/pilot-seed1
python tools/compare_quality_pilots.py .artifacts/device/WORK-0002/pilot-seed0/report.json .artifacts/device/WORK-0002/pilot-seed1/report.json
```

Exit 0 = identical measured fields; 1 = divergence; 2 = invalid/incompatible
receipt. Do not compare older, unseeded reports with these receipts. If an input
digest differs, check tokenizer/framing first. If only state differs, inspect
the strict load/state fingerprints. If those match but generated IDs differ,
investigate execution determinism before attributing the drift to model capacity.

## Evidence and remaining work

- Cloud host: Linux, Python 3.12.16; no ADB/physical A72, pinned Windows venv or
  local pinned model artifacts. An actual seed-0 launch stopped at artifact
  verification with exit 1, before the model or any case ran.
- Test receipts are synthetic; they exercise the tool, not the model.
- The baseline full workflow had two POSIX errors in Windows-junction test cleanup.
  This patch only corrects cleanup in the test helper, not Android staging behavior.
- Independent review of the patch remains pending; no merge, release or APK.
- Next: run both seeds on the pinned workstation, then resume compact export
  work and test the accepted candidate on the A72. Do not weaken the pins to
  manufacture a passing run.
