# Paired loops reached the processed-work limit at bound 36

Smaller pointer-loop text did not move the stock admission boundary. The
failed traces retained finite count ranges, while processing exhausted the
unchanged verifier work budget.

## What happened

On 2026-10-10, [3f4a4393](https://github.com/eunomia-bpf/ebpfos/commit/3f4a4393c6bfa0b49d8d5fa7db00909685e327e1)
published this measured boundary and its adjacent CSVs.
The [next-bounds prototype](../experiments/proto/archive/loops/bpf-loop-paired-kernel-next-bounds/README.md)
changes only guards to 34/35/36 for signed long command ordinals and explicit
volatile byte pointers. Odd-first paired countdown loops keep shared recurrence
bodies and `-fno-strict-overflow` on BPF and separate native entries. Clang
18.1.3/LLVM 18 compiles for BPF v3; one actual KVM guest reporting Linux
7.1.8 #10 loads the programs with stock verifier, JIT and budgets unchanged.

Both forms admit 34/35 and reject 36 at 1,000,001 processed instructions against
the 1,000,000 limit. Admitted ordinal/pointer work is 948,679/948,671, with equal
states: total 27,567, peak 774, maximum per instruction 51. Both failures end
with total 29,205, peak 738, maximum per instruction 48 and mark_read 0.
The final error says BPF program is too large and explicitly names processed
instructions; static entries remain only 155/153 BPF slots.

[Saved traces](../experiments/proto/archive/loops/bpf-loop-paired-kernel-next-bounds/loop-code.csv)
retain captured count 1–36 at the first logged guard and group count 1–17 at
the first logged continuation after a decrement. These are particular states,
not a claim about every explored path or a proof of full loop reasoning.
Only guard bytes 76/84 differ from the preceding admitted bound 33 within
each form; relocations agree. No compiler text growth accompanies rejection.
Both retain sixteen-byte frames and two static stack loads/stores.

All 2,272 admitted BPF and 3,456 separate native checks match an independent
oracle, untimed. The two rejected BPF entries never execute; their native
checks have no BPF counterpart. Current success logs contain statistics only;
failure logs retain detailed output. No JIT sizes for rejected entries are claimed.

Raw: `results/proto-bpf-loop-paired-kernel-next-bounds-20261010/`; historical
reference: `results/proto-bpf-loop-paired-kernel-command-pointer-20261010/`.
The linked reports and adjacent CSVs retain key data; compressed raw remains.
No whole-image batch, changed budget, kernel/product edit or WK gain.

## Root cause

The observed failure is the processed-instruction budget, not an explicit
unbounded-loop or stack rejection. Bounds 34/35 permit at most seventeen
paired groups; 36 permits eighteen. That structural distinction is visible
in source, but identifying a particular pruning failure would be inference.
Final counters and selected logged states do not isolate one verifier mechanism.

## Options and trade-offs

The pointer saves two BPF slots/five JIT bytes at admitted bounds and eight
processed instructions, without moving this 31–36 boundary. Source grouping
changes can trade larger text/frames for fewer loop iterations, but must preserve
all visits and effects. A three-visit control at 36 is a next small question;
this fixture guard is no proposed limit on Linux work.

Keeping paired groups preserves the measured admissions at 34/35 with little
new compiler effort, but leaves 36 rejected. Larger groups preserve visit
order only with correct remainder handling and may increase dispatch branches,
spills and verifier states. Raising the stock budget or removing valid Linux
iterations would evade the intended obligation. The chosen next step is a
small source grouping comparison, with separate admission and execution
evidence; no runtime speedup is established. This fits [design P2/P4/P9](../../docs/design.md).

## Decision and rule location

This remains a bounded prototype fact. [Design](../../docs/design.md) owns faithful
source semantics and the current verifier rules; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns
real execution evidence. Smaller code and finite scalar ranges alone do not
establish stock admission, CPU speed or Linux equivalence.
Related: [pointer progress under the kernel flag](px2-explicit-pointer-keeps-kernel-overflow-flags.md).

## Notice it early

Read the exact rejection and processed-work counters alongside static code
size, frame size and logged count ranges. Keep rejected programs separate from
actually executed BPF checks and loaded/JIT measurements.

## Related lessons

[Pointer progress under Linux flags](px2-explicit-pointer-keeps-kernel-overflow-flags.md),
[three-visit count relations](px2-three-visit-countdown-lost-count-relations.md),
[four-visit work exhaustion](px2-four-visit-groups-retain-bounds-but-exhaust-work.md).
