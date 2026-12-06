# Public-W compile-only candidate for WORK-0003 Stage B

Run `goal-mascot-public-w-compile-20261206` on parent
`64d164447da7944d574dadb746a72c71f674691a`; follows G57-Q3/Q6.
This is compiler preparation, not Stage B execution. The
[upstream v0.4.4 tag](https://github.com/data61/MP-SPDZ/releases/tag/v0.4.4)
was resolved and its detached source checked at
`113c4e47dd94bca9ecab029d2f0abe649bea5c52`. The
[receipt](mascot-compile-probe-20261206.json) records the verified root
tree and its eight immediate Git links. They are source identifiers,
not a recursive/native dependency lock or license approval. No
submodules, native VM or system dependencies were built or installed.

## What compiled

A single 64×128 projection binds the existing Stage A seed-1 public
weights as clear constants. No X or output is staged. Source emits
64 P0-only integer inputs, clear-coefficient multiplies, a private
P0-only output operand for all 128 columns, and explicit check
before the first conditional print. No new shape, input range,
rounding, experiment threshold or registry entry is introduced.
Only the public seed fixture's W was reused; we did not execute the
70-case test on MP-SPDZ. The `256×512` program is not covered.

The [pinned compiler's I/O contract](https://mp-spdz.readthedocs.io/en/v0.4.4/io.html#private-outputs-to-computing-parties)
distinguishes a designated reveal from output on one terminal.
The listing shows the designated output instruction, a MAC check
opcode and later conditional formatting. That ordering does not prove
that the native backend rejects an invalid result or that authenticated
output cannot leak earlier. The compiler counts 192 input units; its
[privateoutput accounting](https://github.com/data61/MP-SPDZ/blob/113c4e47dd94bca9ecab029d2f0abe649bea5c52/Compiler/instructions.py)
includes 128 output-linked input units, separate from the 64
`inputmixed` values directly sourced from P0. `-F 32` describes
usable integer bits in this compilation, not a prime or MAC parameter.

## Reproduce the observed Linux compiler check

From P2PLLM, with a scratch, detached MP-SPDZ checkout verified
against the receipt (no submodule setup needed here):

```sh
python -B tools/mascot_compile_probe.py source \
  "$MP_SPDZ/Programs/Source/p2p_public_w_compile_probe.mpc"
(cd "$MP_SPDZ" && python -B ./compile.py -F 32 -a /tmp/mascot58.asm p2p_public_w_compile_probe)
python -B tools/mascot_compile_probe.py inspect /tmp/mascot58.asm-p2p_public_w_compile_probe-0
python -m unittest discover -s tests -p test_mascot_compile_probe.py -v
```

All commands exited 0 (Python 3.12.16 on Linux x86_64). A second
compilation produced matching listing, schedule and bytecode digests.
Four local tests reject altered input/output parties, unapproved opening
opcode, missing or misordered check, and extra plaintext print.
The scanner checks the listing shape, not VM behavior or general
bytecode safety. Only aggregate provenance and counts are committed.

Next: pin and review the exact native build and recursive dependencies,
actual prime/range, security and OT/MAC settings, fresh real preprocessing,
authenticated role binding, and P0 output/abort semantics. No
`mascot-party.x` run, privacy approval, personal input, network protocol
or device performance measurement occurred.
