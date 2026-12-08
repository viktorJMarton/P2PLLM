# Public Qwen synchronized and delayed two-step control (v1)

Freeze the data, model, projector, A/B0, masked vocabulary loss and CPU
recipe from [the one-step controls](qwen-padded-one-step-control.md).
Use exactly two steps and constant FP32 SGD rate 1/8 (binary exact,
deliberately different from the one-step diagnostic, not tuned for utility).
Do not use dev/test data or persist any model update.

Run four arms starting at the same B0: unpadded pooled SGD, padded workers
synchronized after each step, padded workers merged only after the second
local step, and unpadded workers merged only at the end as an independent
delayed reference. Use seven extra fully masked columns for padded batches.
Each arm sees 20 valid targets: the same 10 targets twice, or eight targets
from worker one and twelve from worker two. No momentum, clipping, dropout,
regularization, or shuffled rows. Unpadded pooling never calls the worker
reducer. The unpadded delayed reference is 0.4*B1+0.6*B2 in FP64, cast once
to FP32, distinct from the tested shared FP32 local reducer.

Require equivalence against the corresponding independent reference in
final B for both distributed-style arms and also first B for the synchronized
arm, using max-absolute <=1e-5 and relative L2 <=1e-4. Require the exact
frozen base and A to remain unchanged, and finite nonzero reference norms.
Report separation only if delayed-versus-synchronized final B exceeds both
1e-5 absolute and 1e-3 relative L2. Missing separation with matching
references is inconclusive, not evidence that the procedures are equivalent.
No claim of quality, real P2P, privacy, activation or mobile training.
