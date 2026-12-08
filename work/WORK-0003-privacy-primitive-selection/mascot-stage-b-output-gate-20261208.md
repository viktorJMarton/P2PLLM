# Local quarantine check for the Stage B synthetic owner output

WORK-0003, iteration 92, run `goal-mascot-stage-b-output-gate-20261208`.
Parent `b7492c03fb831aeabf7301c880e263c76e68be6d`.
This implements only the output/cardinality check in the previously
[fixed Stage B plan](mascot-stage-b-public-w-preflight-20261208.md).
It does not start parties, open any socket, inspect a production transcript,
or attest the supplied process statuses.

## Fixed source and format

The pinned MP-SPDZ checkout was exactly
`113c4e47dd94bca9ecab029d2f0abe649bea5c52`. The real compiler ran again
with the fixed prime and generated the four existing artifact digests
unchanged. The compiled instruction checker again observed P0-only output
after the explicit integrity-check opcode; source order is not runtime proof.

At that revision, the precision-zero vector path in
[Processor/Instruction.hpp](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Processor/Instruction.hpp#L1643-L1665)
prints a bracketed list separated by comma and space.
[SwitchableOutput](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Tools/SwitchableOutput.h#L70-L74)
requests signed human output, and
[modp](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Math/modp.hpp#L332-L343)
subtracts the prime once above the midpoint. The checker compares already
centered integers directly; it does not apply the modular decoding twice.
The exact tape's `print_ln_to` supplies the constant marker and newline.

The future operator should use separate fresh private program-output files
for thread 0, not parse mixed stdout/stderr. At the pinned revision
[`-OF`](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Processor/OnlineOptions.cpp#L86-L98)
takes a path prefix and the
[redirection path](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Processor/ProcessorBase.cpp#L30-L46)
opens each role's named capture. No combined log or alternate prefix gets
treated as a successful evidence substitute.

## Offline check and observed limits

After both exits have been observed by the eventual trusted harness and the
output files closed, the standalone check takes the two files and actual
exit codes from that run:

```sh
python3 tools/check_mascot_public_w_output.py \
  --owner-output OWNER_CAPTURE --helper-output HELPER_CAPTURE \
  --owner-exit OBSERVED_P0_EXIT --helper-exit OBSERVED_P1_EXIT
```

It requires a bounded, single 128-integer frame and exact oracle digest from
P0, a byte-empty P1 capture, both supplied statuses zero, and separate local
regular files. It prints only a scalar JSON check result and never echoes
capture contents on error. Keep any raw captures and role output out of source
control. Do not treat the helper file as evidence of what the helper did or
did not learn through other channels.

Four focused tests passed, including a real subprocess CLI with a fabricated
matching capture and empty helper file, a nonzero-exit gate, duplicate and
malformed frames, oracle mismatch, and aliased capture rejection. The synthetic
test vectors come from the independent existing plaintext oracle. None of
these files were produced by a running MASCOT party. Complete runtime
confinement, TLS, two real exits, live OT/MAC behavior and qualified review
remain open.
