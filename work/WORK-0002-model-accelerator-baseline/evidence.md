# WORK-0002 evidence

No implementation, model benchmark or security evidence yet. Add reproducible commands/results when executed.

## Superseding preparation observations, 2026-10-22/23

Modelresearch resolved immutableQwen revisions/config/tokenizer/license hashes
and pinnedcandidateExecuTorch source in config/model-baselines.json; see model
handoff for actual upstream loader/token/clock limitations. Research is not
model/reference/export/numerical-quality/phone inference evidence.

Collector host regression suite16passed. Independent reviewer2026-10-23 reran16
and resolved4 earlier lifecycle/durability/numeric findings. Chelpercrosscompile
NDK27/API26arm64 succeeded; sourceSHA7adbf204556b15d60fa1a2c0b440403e0f545aa1fc8d0430d1c4d2dfc633c76d,
binarySHA63b3df8b508321e3c611842672b0222547f117bc0f18fe5d5558aa886a5bd3be.
Actual SM-A725F/Android14/API34/SM7125 inventory: OS-visible MemTotal5625888KiB.
probe003 initiallynullRAM due CRLF parser, fixed+regression probe004 observedRAM.
Actual nativehelper-device001 cases normal/timeout/HUP all3passed; sampleRSS
4752/4616/4724KiB, timeoutwall1042.679ms andHUP238.366ms. These are tiny system
command probes, explicitly native_helper_validation_not_model_benchmark.
Localreports .artifacts/phone-benchmark/{device-probe-004,helper-device-001}/report.json.
No device serial/prompt/tensor/rawrunneroutput logged.

2026-10-23 currentphoneprobe is blocked; prior physicalproof not relabelled as
currentapp/device validation. Exportwrapper synthetic9tests initiallypassed,
complete dependencyclosure+interruptedstatus reviewfixes inprogress. Modelagent
resolved60exactversion/hash dependencies in isolatedvenv; install/export outcome
not inferred. NoactualQwenmodel/PTE/inference throughput/TTFT/memory measurement
yet. WORK2acceptance remains open; no approved privacy profile or fakebenchmark.

## Observed guarded export attempt and diagnosis, 2026-10-23

Primary records actual model-agent attempt at
.artifacts/exports/qwen-exec-20261023-001/: export-provenance status failed,
reason export_process_failed; worker-result phase export_pipeline, no PTE.
Earlier statement weights-not-loaded applies only to preparation checkpoint;
failed execute does not prove whether weights were loaded. No phone inference,
backend placement, load/TTFT/tps/memory or numerical validation result exists.

Follow-up investigator sqlite-layer, unchanged production source, reports
.artifacts/exports/config-probe-20261023-001/: original Hydra +base.* config
reaches no-op export; removing + fails ConfigCompositionException. Actual
pipeline reaches explicit pre-load sentinel at safetensors.load_file,13 installed
source hashes match, no forbidden serialization/network. Sentinel stops before
tensor loading. Exact original export failure is still unknown. Next actual
retry needs sanitized exception type/static traceback, retaining guards and
process cleanup; no runtime/backend/quantization substitution. WORK remains open.

## Export attempt stopped for concrete logging hazard, 2026-10-23

Run run-20261023-export-logging-01, WORK-0002. Investigator's single retry passed
60dependency/source guards and actual safetensors loader returned. This is not
PTE/numerical/phone/backend acceptance. Pinned builder.py::_export lines216/217
contains unconditional logging.info f-strings for example input tensors/kwargs;
Hydra default INFO FileHandler writes export_llm.log. Investigator observed
current file0bytes (without reading payload), stopped only owned worker before
that export path, existing parent WindowsJob cleanup applies. Actual terminal
cleanup/result must be recorded by investigator; no successful export claimed.
Independent reviewer confirmed source hazard and withdrew prior no-blocker for
further WORK2 export execution until corrected/reviewed. Prior review covered
stdout/stderr discard but missed in-process file logging. WORK14 tested APK and
its delivered/source commits05768cc/3810a4f are unaffected.

Authorized next bounded change: pre-import logging emission guard plus explicit
Hydra disabled logging/output metadata policy, meaningful late-handler/actual
Hydra no-model canary regressions, sanitized bounded exception types/static
frames including SystemExit. Keep all hash/closure/serialization/network/process
cleanup guards. No second actual model attempt until affected independent review.
Implementation owner sqlite-layer after own meeting9, reviewer product-review
after own meeting15, primary integration/checks/push. No privacy guarantee follows.

### Dated correction superseding the earlier zero-byte containment claim

2026-10-23, after owned-job cleanup: investigator reports BOTH current and
prior quarantined export_llm.log were4435bytes. Bounded in-memory classifier
found tensor representation plus inputs/kwargs markers. No raw content or tensor
values printed into handoff. Therefore the earlier0B observation was only a
stale snapshot: stopping BEFORE any logging/no tensors ever persisted is FALSE.
Root explicitly corrected this claim to owner. Known scoped raw log files were
removed; sanitized classification/disposal report retained under ignored export
artifacts as logging-containment-report.json. No general no-leakage claim.

Known owned worker PIDs21300/15880 remaining0; existing parent WindowsJob cleanup
completed, wrapper failed export_process_failed. No successful PTE/inference.
This is an actual logging failure and cleanup, not a successful privacy test.
Independent reviewer informed; execution remains blocked until logging repair
and affected review. Public-model export example tensor logging is unacceptable
under repository policy even though no phone/private computation was executed.

### Affected logging repair review outcome

Independent product-review verified exact wrapper23197A3A35FC98BD9440B19CF8E2B96EF4BE516B691E1817F614E7045AB45B6C,
independently reran19 tests (exit0) and inspected actual Hydra probe script and
report (not merely an implementer summary). Real installed entry with no-op
model, official-wheel-verified builder input/kwargs logsites, Hydra reset,
logging.disable(0), late/direct FileHandlers and scoped canary scan passed;
files empty/noHydralog. Specific trusted Python/Hydra logging execution blocker
resolved; no remaining blocking source finding in this repair. Prior incident,
raw-log disposal and dated correction remain recorded. No OS/native sandbox,
model export/PTE/numerical/backend/phone acceptance follows. Root final frozen
workflow/docs checks and source commit/push are next. No actual model rerun in
this bounded repair checkpoint; next WORK2 owner resumes reviewed guarded export
then numerical/runner/backend/device validation, not unsafe fallback.

### Frozen integration checks, logging-final-001

Windows11/Python3.12.0. Common docs profile exit0:665packagechecks plus agent
meeting policy pass. Common workflow profile exit0:68tests/67pass/1Windows
symlink privilege1314 skip. Reports under
.artifacts/checks/WORK-0002/logging-final-001/{docs,workflow}/report.json.
Stable canonical source fingerprint: 8fc8fe78e0db1d10941f4272f4852a606cda385cfa4bb550eb27efdc3b1f7f5a.
Observed source dirty on3810a4f; these reports identify pre-commit source,
not a rerun against a future commit. Rust/Android code/config/artifacts unchanged
since previously reviewed05768cc; no redundant product rebuild performed.
Independent affected logging review passed exact code and19targetedtests/probe.
This log continuation is metadata only; final docs inventory/check and exact
source commit binding/push remain to follow. Model export is NOT rerun or passed.

### Actual reviewed repair push and handoff receipt

Branch work/WORK-0002-phone-baseline; exact source commit
058c55fac095473308b5cdbe571f81351b02fa90 independently bound by product-review:
NO BLOCKER for bounded development checkpoint; wrapper/test hashes match and
Android/Rust/config unchanged versus3810a4f. Actual gitpush exit0; subsequent
ls-remote exit0 returned058c55fac095473308b5cdbe571f81351b02fa90, equal sourceSHA.
This is observed synchronization, not planned push or AI/privacy acceptance.
Metadata follow-up records this already-observed source push; its own finalpush
and remoteverify happen after finalscopedreview. Continued administrative record
of iteration19; no new model/code development or counter reset.

Next responsible owner: primary assigns available model researcher to execute
reviewed guarded exporter with sanitized diagnostics, then pin/validate numerical
reference, PTE/tokenizer, matching Androidrunner and actual backend placement
before repeated A72 load/TTFT/decode-throughput/peak-memory/thermal trials.
Original failed export's exactcause remains unknown; guardprobe is not a model
export. No unsafe logging/pickle/runtime/backend fallback. WORK-0002 and privacy
WORK-0003 remain in_progress. No actualmodelworker remains running.

## Actual A72 inference checkpoint (2026-10-23 UTC)

[Portable sanitized observations](phone-observations.json) preserve all three
trials, device inventory, exact artifact hashes, recipe and source-receipt hashes.
Qwen3-0.6B revision c1899de289a04d12100db370d81485cdf75e47ca,
ExecuTorch revision3b60683923245cf472b7323426920e15623ba361,8da4w,4CPU threads.
Native ARM64 runner build and all five staged device hashes verified. Export
worker completed; parent output-location check failed. A separately verified
copy recovered the PTE without rerunning export or rewriting failed provenance.

| Trial | Load ms | TTFT ms excluding load | Decode tokens/s | Peak child RSS KiB |
| --- | --- | --- | --- | --- |
| 1 | 4070 | 567 | 21.642 | 1014616 |
| 2 | 1576 | 224 | 21.860 | 1014640 |
| 3 | 1568 | 230 | 21.679 | 1014516 |

Each child exited0 with63 decode-loop tokens; excludes the first prefill token.
Fresh processes; OS cache uncontrolled. A72 SM-A725F/Android14/API34,
USB connected, battery27.0-27.1C, reported thermal status0. Three short runs
cannot establish sustained thermal behavior. Peak RSS is wait4 child ru_maxrss,
not device/GPU total. No prompt or generated response is persisted in evidence.

Collector intentionally returns2/status incomplete: actual backend placement and
reference numerical/quality validation remain open. Static placement probe001
failed with a generated-accessor TypeError; no backend proof is inferred.
WORK-0002 remains in_progress; WORK-0003 privacy is unchanged. Android app
inference is not implemented by this tooling checkpoint; unchanged APK0.2.0
still provides local diagnostics. Next owner primary: numerical/response-quality
check and explicit placement evidence, then bounded Android local question/answer
integration with visible progress, cancel/error states and real-phone acceptance.

Independent product-review found no blocking issue in the exact exporter,
shared compiler, native build and staging source snapshots;22 exporter and20
phone tests passed independently. Exact latest-commit review/push is pending
until recorded below. No release or completed model-feasibility gate is claimed.

Final frozen checks: Windows11/Python3.12.0, tools/run_checks.py profiles docs and
workflow, WORK-0002/run sprint02-final-002: both exit0/passed; source fingerprints
stable within each run. Docs677 package checks plus journal policy; workflow75
tests (74passed, one Windows symlink privilege1314 skip). Reports under
.artifacts/checks/WORK-0002/sprint02-final-002/{docs,workflow}/report.json.
Applicable product source unchanged, so Rust/unchanged APK not rebuilt. Current
source uncommitted on42b4a0c. Final native helper incremental006 pending;005
runner was already built and actually executed on phone. Successor independent
reviewer available for latest source commit; final push still pending.

Native006 final shared-verifier recipe subsequently passed all six phases/exit0; runner SHA3e9c443f82d9765a74cc66ed29c2c5d650ffc34c744ac9c8e4c9430b19b44b71 unchanged from actual phone trials. Report .artifacts/native/run-20261024-006/report.json. No new model export or additional trials.

Execution note: outer PowerShell redirected-console session006 reported exit1; the Python receipt reports passed and all six actual phase subprocess exits are0. Do not relabel the outer exit as0. Artifact matches previously successful build005 and phone execution; this wrapper discrepancy remains noted, not a model/backend acceptance claim.

## Pinned Linux reference input staging

Run `goal-linux-qwen-assets-20261205`, baseline `54e55ac8d432e92ca0b7aa538b03f7038d7c360c`.
`tools/stage_qwen_reference_inputs.py` stages only the exact existing official
Qwen3-0.6B safetensors input set, from
[revision c1899de](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca).
It checks the size and SHA-256 of every input, publishes no incomplete
download, and defaults to offline verification. Existing bad bytes fail
instead of being overwritten. Model packages are never installed or loaded
by this tool.

An actual Linux `--fetch` run and standalone offline verification both
exited 0 with identical receipts for all 8 files (1,519,193,708 bytes).
The 1,503,300,328-byte safetensors checkpoint matches SHA-256
`f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b`.
The artifacts are outside Git; no checkpoint or tokenizer is committed.

On Linux/Python 3.12.16 four targeted tests passed (pin validation, download
and offline recheck, no partial publication, no replacing a bad file).
Separately, the official
[PyTorch CPU wheel index](https://download.pytorch.org/whl/cpu/torch/)
listed torch 2.14.0+cpu for CPython 3.12 Linux x86_64. Downloaded 196,253,793
bytes and verified SHA-256
`a09987c95ec4cffdb6df798d3d641558110a334cfccce22f2f046d83142bc260`.
This is a candidate for an isolated Linux lock, not the existing Windows
pin and not installed here.

The Windows dependency lock and its evidence remain untouched. Next:
resolve and verify a separate Linux/CPU dependency closure before running
the safetensors-only Linux reference. Do not equate any future Linux result
with Windows pilot reproduction or Android measurements.

## Pinned Linux CPU reference

Run `goal-linux-qwen-reference-20261205`, baseline `5d294607bdece3355279c4d1516f7a15bfc5e048`.
The [inference-only wheel lock](../../config/qwen-linux-cpu.requirements)
contains 38 SHA-256-pinned wheels for Linux x86_64 / CPython 3.12. All versions
match existing Windows constraints where used, except the selected official
CPU build of the same PyTorch release (2.14.0+cpu). This is not the Windows
export wheel lock. Wheels were downloaded from the [PyPI index](https://pypi.org/simple/)
and the [PyTorch CPU index](https://download.pytorch.org/whl/cpu/torch/) and
each verified against the resolved SHA-256. No source distributions, CUDA
dependency, ExecuTorch export stack, or dependency upgrades were introduced.
On the fresh isolated Python 3.12.16 environment, hashed offline installation
and `pip check` both exited 0.

Commands once the official hash-matching wheelhouse and Python 3.12 are available
(`WHEELS`, `VENV`, and `MODEL_DIR` are local directories; use a new venv and
a fresh report filename per process):

```sh
python3.12 -m venv "$VENV"
PIP_CONFIG_FILE=/dev/null "$VENV/bin/python" -Im pip --isolated --disable-pip-version-check install \
  --only-binary=:all: --no-index --find-links "$WHEELS" --require-hashes \
  -r config/qwen-linux-cpu.requirements
"$VENV/bin/python" -Im pip check
python3.12 tools/stage_qwen_reference_inputs.py "$MODEL_DIR"
timeout 480 "$VENV/bin/python" -I tools/qwen_linux_reference.py \
  "$MODEL_DIR" ./new-linux-reference-seed-0.json --seed 0
```

The runner rejects unverified input artifacts or a mismatched runtime,
loads the local safetensors checkpoint without remote code or pickle, sets
offline flags, denies Python network calls, and saves only scalar/hash results.
The flags and hooks are not an OS/native-code sandbox. The payload is
the fixed public 13-case fixture, not user data. The measurement host was
Linux x86_64 with an Intel Xeon Platinum 8573C, four CPU inference threads,
CPU FP32, greedy decode, and the same prompt formatting, EOS and generation
limit as the Windows pilot. This is a comparator, not a phone benchmark.

The separate Linux G01 smoke exited 0; all four loading counts were zero.
The state, input token IDs, generated token IDs and normalized answer SHA-256
matched the historical strict Windows G01 receipt in
[quality-checkpoint-20261025.json](quality-checkpoint-20261025.json).
The seven-token answer stopped on EOS without either repetition or stray
directive flags. This isolates the greeting from the older Android symptom
with a full-precision local comparator; it does not identify a sole root
cause for the phone model's different output.

Both complete 13-case runs (seeds 0 and 1, fresh processes) exited 0.
The [portable scalar/hash comparison](linux-reference-pilot-20261205.json)
records 2/7 exact automated successes in each (HU04 and HU11), six unrated
cases, no repetition or directive flags and a token-budget stop at HU12 in
both. G01 matched across both runs and the historical Windows receipt.
However, 8 of 13 cases differed in generated token digest across the two
Linux runs despite identical input token IDs, model state and greedy decode
configuration. This comparison does not isolate a seed effect from process
or computation differences. Run same-seed repeated and single-thread/
deterministic-kernel controls before treating this full pilot as a
numerical parity oracle; the result does not establish a phone-side fix.
Peak process RSS was about 4.73 GiB per run (host-only, no memory budget
acceptance). No generated text, raw token sequences or weights were committed.

Three focused tests passed. The repository `workflow` and `docs` profiles
check the Linux tool/lock, source inventory, and journal; they do not
substitute for independent exact-revision review, which remains open.
The separate development branch is `work/goal-mvp-development`; no
export, Android APK, Windows reproduction, or release was performed.

## Effective greedy decoding

Run `goal-linux-qwen-greedy-20261205`, baseline `3e98da473c044c7a8299b583caf00f4b621d64d5`.
Correction to the [first Linux CPU receipt](linux-reference-pilot-20261205.json):
the previously saved `do_sample=false` was the requested setting, not the
effective mode. The [pinned Transformers default overlay](https://github.com/huggingface/transformers/blob/v5.0.0rc1/src/transformers/generation/utils.py)
treats a value equal to the generic default as eligible for inheritance.
The [pinned Qwen configuration](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/generation_config.json)
sets sampling on. Actual no-weight probe using `GenerationMixin` from the
verified wheel and the locally rehashed pinned generation config exited 0:
the old request resolved to `sample`, and the explicit opt-out resolved
to `greedy_search`. This was a reference-harness bug, not evidence of
nondeterministic CPU kernels.

Shared reference code now passes `use_model_defaults=False, do_sample=False`
to `generate`, verifies the effective mode and fixed EOS/pad/budget/cache,
and saves an effective-mode receipt. Old Windows and Linux records remain
historical observations, not proof that the old mode was greedy; the
Windows comparison utility now rejects receipts with no effective-mode
evidence. The Windows worker shares the corrected source but has not been
rerun on Windows. The Android sampler, model weights, template, tokenizer,
quantization, and export pins did not change.

The Linux runner defaults to the full 13-case fixture and four CPU threads.
The optional `--drift-prefix` keeps exactly G01, HU01, HU02 and their order;
`--threads 1` and `--deterministic-algorithms` are explicit diagnostic
controls, not model changes. The initial within-seed control repeats were
run using the legacy call shape for comparison only. The corrected test
runs used default CPU algorithms and four threads at seeds 0 and 1, each
in its own process. Reproduce with the Linux reference commands above,
new receipt paths, and no diagnostic flags.

Ten legacy three-case control runs exited 0. For HU02, all eight seed-0
controls had the same token digest across both thread counts and both
algorithm settings. Both seed-1 controls (4/default and 1/strict) produced
the other digest. G01 and HU01 were stable across the ten runs. That
is consistent with sampling and independently separates the observed
seed effect from those particular CPU switches; it does not prove a
general determinism property of the backend.

Both corrected, full Linux runs exited 0 with observed `greedy_search`.
[Portable comparison](linux-greedy-pilot-20261205.json): all 13 full
generated-token digests, normalized answer digests and stop reasons agreed
between seeds, with identical model and all input token digests. The same
2/7 automated predicates passed (HU04 and HU11); six cases still require
qualitative judgment. G01 retained the same seven-token EOS result without
repetition; HU12 reached the budget. No repetition or directive flags
occurred in the corrected pilot. The comparator is repeatable under the
observed conditions, not an accepted model, Android remediation or evidence
of learning. No output text, token sequences, or model weights were saved.

Four targeted regressions added (effective-mode acceptance and denial,
bounded fixture prefix and flags); docs and workflow profiles were run.
Independent review of this exact change, Windows execution, device
validation, and held-out adapter controls remain open. No merge or release.

## Host reference first-token timing

The [opt-in measurement](linux-greedy-ttft-20261208.md) distinguishes first
generated token, subsequent decode, load and process RSS on the same pinned
Linux CPU reference. It is not the phone's TTFT, a model-quality change, or a
different runtime's speedup.

## Archived A72 measurement summary (2026-12-08 UTC)

`python3 tools/phone_benchmark.py summarize --receipt work/WORK-0002-model-accelerator-baseline/phone-observations.json`
recalculates the three historical rows offline from observer timestamps and
successful child records. Each input must contain all scheduled trials, in order;
stored metrics inconsistent with the observer are rejected. Only the derived
fields are emitted. This checks internal consistency, not authenticity.

The decode windows were 2911, 2882, and 2906 ms, each with 63 decoder-loop
tokens. The median was 21.679 tokens/s (about 1301 tokens/min as a unit
conversion). Fresh processes did not control the OS cache; these short trials
do not establish sustained performance. The October 24
[APK run](../WORK-0015-android-local-inference/evidence.md) established a separate
bounded offline app path, not app throughput or the current build.

A repeat of the old rate uses the same archived A72 runner, model, tokenizer,
fixture and settings, with exact artifact hashes, verified model/OS and
per-run timestamps, counts, power/thermal context, failures, load and runner
TTFT. A current APK experiment instead records its own APK and test hashes,
device and UI/app timing; it cannot be substituted into the runner table.
A generic remote physical handset can smoke-test installation and basic
offline JNI behavior, but cannot verify A72 speed or the
[separate physical Android/Linux LAN gate](../WORK-0004-session-conformance/brief.md).
The summary command did not run ADB or an APK. Review and current gates remain open.
