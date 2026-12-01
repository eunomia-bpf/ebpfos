# The differential runner expects compressed derived units

An orchestration input can have the right IR content but the wrong storage
format. A failure before either guest starts is an input-decoding failure,
not evidence about compiler semantics or stock admission.

## What happened

On 2026-10-10 [ba7fd7ef](https://github.com/eunomia-bpf/ebpfos/commit/ba7fd7ef)
retained the following initial failure during the mutable-array differential.
`run-scalar-differential.py --bpf-unit` always gzip-decompresses its input;
the filename does not select a format. Passing derived raw bitcode failed
with `BadGzipFile: Not a gzipped file (b'BC')` before either KVM guest ran.
Compressing that same derived unit fixed the invocation. Canonical IR stayed
at its existing path.

Evidence: [raw archive](../../results/v-finite-loads-20261010.tar.gz),
`unit-format-error.log`, `differential-unit-format-error/commands.json`, and
the successful `differential-fixed/commands.json`. This is an orchestration
format fact; the rejected invocation provides no execution evidence.
The corrected original cache-mode body then matched 4,096 separate
native/BPF KVM pairs and independently admitted with 50 processed
instructions. That execution belongs to the corrected invocation, as
[the mutable-read lesson](mutable-table-loads-stay-live.md) records.

## Root cause

The runner's input contract gzip-decompresses `--bpf-unit` regardless of
filename. The raw bitcode magic `BC` was not a gzip stream. Canonical IR
identity and content were unaffected by compressing this small derived unit.

## Options and trade-offs

Compressing the derived unit meets the existing recipe and reduces storage
with small orchestration effort; it changes no LLVM or Linux semantics and
no verifier rule. Adding explicit format detection could improve a future
runner, with maintenance work, but guessing from filename alone would remain
fragile. Copying canonical IR to work around this error would waste shared
disk and would not fix decoding. [Design P4 Measurement](../../docs/design.md) needs
actual guest comparisons, and [CONTRIBUTING.md](../../CONTRIBUTING.md) separates setup
from execution. No runtime-performance claim follows from this format fix.

## Decision and rule location

[The scalar differential runner](../../experiments/v-verifier/run-scalar-differential.py)
owns this compressed input interface; the invocation supplies a gzip-derived
unit. The shared-disk rule remains in [implementation.md](../../docs/implementation.md),
without another product admission gate. Failed pre-guest commands stay in raw.

## Notice it early

Read the runner's decoding path and inspect input magic before interpreting
a failure. Keep initial commands, decode stderr and successful commands
together, and confirm guest evidence belongs to the corrected invocation.

## Related lessons

[Required test input](test-runner-required-input.md),
[narrow scalar diagnostic ABI](narrow-scalar-differential-driver.md),
[shared disk pressure](../../docs/dev/lessons/disk-pressure.md),
[live mutable table reads](mutable-table-loads-stay-live.md).
