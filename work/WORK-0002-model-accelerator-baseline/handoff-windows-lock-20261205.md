# WORK-0002: restore the pinned Windows reference lock in a fresh checkout

Run: goal-lock-20261205-1610. Parent: `085c9edfb7cfdea8a8fc3040b637c2493dfdd584`.
Role: testing; persona: Skeptical behavior-focused verification engineer.
Scope: reproducibility tooling for REQ-001/010. No runtime or dependency pin changed.

The reviewed Windows CPython 3.12 requirements lock was only under ignored
`.artifacts`. The 60 ordered package records in the committed manifest are
sufficient to reconstruct it without resolving or installing packages:

```text
python tools/restore_qwen_lock.py
```

Observed on Linux Python 3.12.16: a fresh checkout produced the exact 5,786
bytes and the pinned SHA-256
`a678976eb5439596e243c9e536294d8994686df00f6156ab2a59c2c99d207b83`.
A second call verified the existing bytes without changing them. The real
exporter lock parser verified all entries. The tool does not overwrite a
different local lock or accept a different package/version/hash or ordering.

## Remaining Windows wheel gate

[PyPI ANTLR 4.9.3](https://pypi.org/project/antlr4-python3-runtime/4.9.3/)
supplies an sdist only. Its downloaded SHA-256 matched the existing manifest.
The Linux diagnostic installed only hash-checked setuptools 77.0.3 and
wheel 0.45.1 in an isolated venv, then ran:

```text
SOURCE_DATE_EPOCH=1636156800 python -m pip wheel --no-deps --no-index --no-build-isolation --wheel-dir dist antlr4-python3-runtime-4.9.3.tar.gz
```

The build exited 0, but its SHA-256
`59f44d81e32d872dfcab655f61f85343e704d4b37ead0e7a717f5ab95933dd2b`
differs from the reviewed Windows wheel
`341e0d5045dbbb2c941661537e47d0c2ad4a3e1dd0d433b0c964b8baf1b8be9a`.
No wheel substitution, full environment install, or inference was attempted.
The difference is not attributed to an unverified cause.

Next: perform a bounded build/verify trial on a Windows x64 CPython 3.12 runner;
if its hash also differs, recover the original reviewed wheel or review a
separate compatibility baseline. Do not update the existing hash to bypass
the verification gate. Then stage the other pinned wheels and model/checksum
inputs for the two reference runs. Physical A72 and independent review remain
separate acceptance gates.

## Windows runner trial

A bounded Windows 2022 workflow uses x64 CPython 3.12.0 and the equivalent
isolated build recipe. The workflow is push-triggered only for the two probe
paths on the dedicated goal branch, with a read-only token and a 12-minute
limit. Inputs are hash-checked before build; the trial does not run inference,
persist the wheel, or replace a pin. Exit 0 means the wheel hash matches;
exit 1 records a mismatch; exit 2 records a failed prerequisite/build. A
workflow file or successful syntax check is not execution evidence. Verify
the exact GitHub run and job logs before using the result.

Observed on 2026-12-05 UTC: the workflow commit
[`e645bec`](https://github.com/viktorJMarton/P2PLLM/commit/e645bec7e018c527f4d554e006d53f87d6defc0c)
triggered [run 47541332155](https://github.com/viktorJMarton/P2PLLM/actions/runs/47541332155).
GitHub's [job annotation](https://github.com/viktorJMarton/P2PLLM/actions/runs/47541332155/job/145740043665)
says the account is locked for billing and the job did not start. No Windows
build or model run occurred. Do not retry repeatedly against the unchanged
lockout and do not provision paid compute. Retry when the account owner
resolves the lock or a compatible Windows host becomes available.
The probe itself reproduced the same digest mismatch on Linux; docs passed,
and the workflow check suite reported 107 passed and 2 skipped locally.
