# First-token timing on the pinned Linux CPU reference

WORK-0002 iteration 91; run `goal-linux-greedy-ttft-20261208`; baseline
`6e06a1d1626aa01df8428c3025f06a5d8d497ca3`. Physical Android/Linux
interoperability still awaits authorized hardware. This is a separate
latency measurement, not a way to pass that gate.

The opt-in `--measure-ttft` records a monotonic timestamp when the first token
has been appended to the prefix. It never requests termination, reads no
token values and fails closed if its first callback is not at prefix length
plus one. In the installed, locked Transformers 5.0.0rc1
`generation/utils.py` greedy loop (installed source SHA-256
`740bbef8d34967feb21a2309c2e15b1357013b2db62fdc9ba56dabe0e69e2715`),
token concatenation precedes the stopping criteria call. Time starts immediately before `generate`, after Python
prompt tokenization and mask setup. The result is a CPU callback observation,
not a UI/display time or a separate hardware-prefill measurement. Decode
rate is `(generated_tokens - 1) / (return_time - observed_first_time)`;
one-token output has no reported decode rate. The timing can include callback
and return overhead. Model load time and process high-water RSS are separate.

Run the frozen 13 public cases with seed 0, effective greedy, deterministic CPU
algorithms, an uninstrumented four-thread control, then four instrumented
new processes at 1, 4, 4, and 1 threads. Fix the model, tokenizer, corpus,
generation parameters, and case order. Compare generated-token and parsed
answer digests with the same-run uninstrumented control and the prior
corrected four-thread reference before interpreting performance. Aggregate
medians describe only this fixed ordered pilot and this host. Fresh processes
do not establish cold filesystem cache; the first case can include CPU warmup.
No real user prompt, held-out split, training or phone run is involved.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PINNED_PYTHON" -I -B \
  tools/qwen_linux_reference.py "$PINNED_QWEN" NEW_RECEIPT.json \
  --seed 0 --threads 4 --deterministic-algorithms --measure-ttft
```

## Observed

All five pinned Linux invocations exited 0 (Intel Xeon Platinum 8573C, Linux
6.18.64 x86-64, nine visible logical CPUs, Python 3.12.16, Torch 2.14.0+cpu).
The [scalar receipt](linux-greedy-ttft-20261208.json) retains all 65 case
timings and five fresh process observations, including the control. All 13
case IDs, token input and generated token digests, trimmed answer digests,
token counts, stop reasons and deterministic evaluations matched the
uninstrumented control and prior corrected pilot in every run. Still only
2/7 automatic fixture matches; six cases require human evaluation. Model
identity, state digest, runtime lock and effective greedy settings matched.

| Run (in order) | CPU threads | Median first token (s) | Median after-first tokens/s | Process peak RSS (KiB) |
| --- | ---: | ---: | ---: | ---: |
| 0, uninstrumented | 4 | not measured | not measured | 4,752,272 |
| 1 | 1 | 0.596 | 4.699 | 4,752,172 |
| 2 | 4 | 0.486 | 7.848 | 4,752,880 |
| 3 | 4 | 0.448 | 8.427 | 4,752,860 |
| 4 | 1 | 0.578 | 4.753 | 4,752,256 |

Four threads performed better on both descriptive timing measurements on
this host, at about the same peak process RSS (about 4.53 GiB). No confidence
interval, thermal, device, model-quality, or product speedup claim follows.
Use the same boundary separately on the actual mobile runtime before making
phone performance or thread-count decisions. Seven focused Python checks
passed; independent review remains open.
