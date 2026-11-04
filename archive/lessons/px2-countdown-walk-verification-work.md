# Countdown saves verification work without changing code size or admission

Equal instruction counts concealed different stock verification work.
Countdown reduced completed work in two bounded branching walks, but neither
changed admission nor made the next bound affordable. The source rewrite
changed several emitted induction and addressing details, so one compare
instruction cannot receive all the credit.

## What happened

On 2026-10-10, [commit `3f68377c`](https://github.com/eunomia-bpf/ebpfos/commit/3f68377c5afedfc2228b5b8b81fc91a10159144c)
published the following paired progress control and retained its data.
The [countdown prototype](../../experiments/proto/archive/loops/bpf-loop-countdown-progress/README.md)
paired count-up and countdown progress at guarded bounds 31, 32 and 33 in
one KVM guest. Both capture a 64-bit count, perform the same circular record
visits and consume the same forward/backward command sequence. Stock
verifier, JIT and budgets remain unchanged. Clang 18.1.3/LLVM 18 generate
BPF v3 code; the guest reports Linux 7.1.8 #10, built October 6, 2026.

The [admission extract](../../experiments/proto/archive/loops/bpf-loop-countdown-progress/admission.csv)
records count-up/countdown processed instructions of 976,420/359,921 at
bound 31 and 924,191/658,361 at bound 32. All four admit. Both bound-33 forms
stop at 1,000,001 against the 1,000,000 work limit, reporting `BPF program
is too large` and load -7/E2BIG. Stopped statistics are not completed costs.
The 2,080 admitted BPF checks and 3,168 native checks agree with the
independent oracle, including empty sentinels. Execution covers every valid
guarded count for the recorded inputs and four command patterns.

All six entries have the same 536 ELF bytes, 67 slots/63 instructions,
11 conditional branches and eight direct calls in the same order. Admitted
programs each have 659 translated slots and 3,872 JIT bytes, including a
328-byte entry. All 14 BPF frames report zero bytes. Countdown saves work
without reducing these sizes, and its peak states increase by 10 at bound 32.
Equal code sizes do not predict verification work or peak states.

## Root cause

The [loop extract](../../experiments/proto/archive/loops/bpf-loop-countdown-progress/loop-code.csv)
also shows that this is a comparison of complete compiled source forms.
Count-up increments a scalar and compares `w8 < w7`; its command ordinal is
i32 in optimized IR, and command addresses are rebuilt each visit. Countdown
decrements `r7`, compares against zero in 64 bits, promotes the command
ordinal to i64, and code generation keeps an advancing map pointer in `r8`.
Registers, instruction placement and relocation offsets change too. It would
be incorrect to attribute the entire saving to one comparison instruction
or to infer a specific pruning mechanism from these totals.

Detailed rejected bound-33 logs show both guards narrowing `R7` to 1–33;
countdown's first continuation narrows it to 1–32 while its command pointer
advances by one. This bounded countdown still runs out of verification work.
Successful logs contain only final statistics, with no detailed states.
The result supplies neither a general cutoff nor Linux/WK admission credit;
no cycles or bounded-step re-entry costs were measured.

## Options and trade-offs

Keeping the count-up form preserves the source contract with no new compiler
effort. This countdown preserves visits and command order in the masked
fixture, but a generic Linux rewrite would need overflow, loop-exit, address
and observable-effect proofs. It can change proof work without reducing
code size or runtime cost. Splitting a loop into resumable steps adds state,
entry and ordering obligations and was not measured here. Capping visits
changes valid source work; changing stock budgets violates the design.
These alternatives follow [design P2–P4/P6 and Execution](../../docs/design.md).

## Decision and rule location

Treat the result as a source-equivalent fixture comparison under
[design Measurement](../../docs/design.md), not a general countdown lowering or a
Linux admission gain. [Implementation](../../docs/implementation.md) still assigns
whole-image credit to WK. The lower completed work and larger peak-state
count remain distinct observations, with no isolated pruning explanation.

Raw: `results/proto-bpf-loop-countdown-progress-20261010/`, including saved
sources/compiler output, compressed KVM serial and guest archive, complete
stock logs, public code dumps and the archive of generated work. The cited
README analyzes this run and adjacent CSVs retain its small key data. Raw
remains; archived uncompressed work retires only after analysis and data
are pushed. No full-image batch or product/kernel change.

## Notice it early

Compare induction widths, command addresses, register use and relocations,
not only byte counts. Preserve source visit/order semantics in controls.
Record completed work, stopped work and peak states separately, and keep
unavailable success traces explicit before explaining an apparent saving.

## Related lessons

- [Equivalent guard forms compile identically](px2-wide-guard-source-forms-merge.md).
- [Wide counts preserve guard correspondence](px2-wide-count-keeps-guard-correspondence.md).
- [Guarded counts can lose their relation](px2-guarded-count-range-lost-before-loop.md).
- [Count direction changes stock work](px2-loop-counter-direction.md).
