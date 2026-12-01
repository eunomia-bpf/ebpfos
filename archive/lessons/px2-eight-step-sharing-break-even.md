# Holding group width equal changed the apparent sharing threshold

A smaller shared loop body can look profitable against a wider inline body
even when sharing alone increases text. Width, reuse, proof work and execution
cost need separate comparisons before the compiler selects placement.

## What happened

The 2026-10-10 [cb49626c](https://github.com/eunomia-bpf/ebpfos/commit/cb49626c)'s [prototype and analysis](../../experiments/proto/archive/loops/loop-eight-step-sharing/analysis.md),
[program results](../../experiments/proto/archive/loops/loop-eight-step-sharing/results.csv),
[savings](../../experiments/proto/archive/loops/loop-eight-step-sharing/savings.csv),
[checked outputs](../../experiments/proto/archive/loops/loop-eight-step-sharing/checks.csv) and
[function sizes](../../experiments/proto/archive/loops/loop-eight-step-sharing/functions.csv)
record one-vCPU/4-GiB KVM on unchanged stock Linux 7.1.8 #10. Clang/LLVM
18.1.3 compiled matching C at O2 for native x86/BPF v3. Raw:
`results/proto-loop-eight-step-sharing-20261010/`.

Eight programs vary 1/2/4/8 distinct bound-127 recurrences and inline versus
shared eight-step bodies. Both forms retain the same countdown and inline
4/2/1 remainders. Each recurrence has distinct seed/result constants, and
every update writes a volatile field. All eight loaded on stock verification.
All 64 BPF/native batch sums and final fields matched the independent
single-step oracle; inputs remained unchanged.

Sharing increases one-caller JIT text 554→595 bytes, then reduces it
1,017→904 for two callers, 1,928→1,507 for four and 3,778→2,741 for eight.
The first tested saving is at two callers. Each inline recurrence is 443
bytes against 289 shared, plus one helper of 195. Entry bytes match, and
loaded metadata retains all distinct callers. Savings are `154*N - 195`
JIT bytes and `23*N - 28` translated slots for these four measured cases.
Eight-caller text falls 27.4%, excluding allocation padding and metadata.

The [previous width/reuse control](../../experiments/proto/archive/loops/loop-group-width-reuse/analysis.md)
recorded 900 bytes for one-caller sixteen-step inline code versus 595 for
eight-step sharing. The apparent saving against that wider baseline changed
width and sharing together. The same-width comparison instead adds 41
bytes. Earlier results explicitly left this sharing-only threshold open.

## Root cause

Inlining repeats the eight updates in each caller; sharing replaces them
with a call while keeping seven possible remainder updates inline.
Actual JIT retains 15 static update stores per inline recurrence, seven
per shared recurrence and eight in the helper. Removing repeated text pays
for that helper at two tested callers, rather than one. These coefficients
and thresholds belong to this body/compiler; they are not a product rule.
Inference: the earlier one-caller saving cannot be assigned to sharing,
because width changed too. The equal-width objects isolate that text effect
for the four tested caller counts. [Matched comparisons](../../experiments/proto/archive/loops/loop-eight-step-sharing/savings.csv).

Sharing reduces processed instructions by 303/645/1,317/2,661 across
1/2/4/8 callers, with the 1,000,000 limit unchanged. Total states rise by
1/0/2/3; peak states match within each pair (30/74/128/232). Text length,
processed work and explored states remain separate measurements. Across
caller counts, entry dispatch also changes, so those comparisons do not
isolate callee proof cost. No individual state-difference cause was measured.

All 42 ELF functions emit zero BPF stack sizes; machine frames and calls
remain. No cycles were measured, and earlier timing controls cannot price
this guest. Aggregate values do not prove every input, dynamic volatile
update, source fault or concurrent observation. These toy counts give no
Linux-function or WK admission credit, nor cross-entry text sharing.

## Options and trade-offs

Keep group width equal when measuring the effect of sharing, then vary
caller reuse. Smaller groups and shared bodies are distinct choices, with
different text and call costs. Inspect the complete loaded closure and
measure timing separately before selecting placement. These options fit
[Design P2–P4/P6/P9](../../docs/design.md), with compiler-placement effort and no
general policy chosen. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock
admission and real execution evidence.

Inlining avoids a call but repeats machine text; sharing adds helper text
and calls while reducing repeated text. Smaller groups shorten inline tails
but execute more group iterations. Implementing placement in the C++ compiler
costs analysis and requires preserving Linux's dynamic stores, faults and
ordering, not just these checked final values. Stock proof work is measured
separately from text and runtime, with no verifier budget change. No cycles
were measured here, so a text break-even does not choose the fastest form.
[Program/function data and limits](../../experiments/proto/archive/loops/loop-eight-step-sharing/analysis.md).

## Decision and rule location

Use equal-width comparisons to attribute sharing, then measure reuse and
timing separately. [Design Compilation/P2–P4/P6/P9](../../docs/design.md) owns faithful
compiler placement; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns stock admission and
execution evidence. The prototype chooses no universal width, Linux-function
rule or complete-image admission gain.

## Notice it early

Report the entry, all retained callers and the shared helper from loaded
metadata. Compare matched-width pairs and keep JIT bytes, translated slots,
processed instructions, total/peak states, machine frames and timing distinct.
An apparent saving in one caller against a different width is a prompt for
this matched control. [Eight loaded closures](../../experiments/proto/archive/loops/loop-eight-step-sharing/functions.csv).

## Related lessons

[Group width and reuse](px2-group-width-reuse.md),
[reuse among callers](px2-loop-shared-body-reuse.md),
[single-caller width](px2-loop-shared-group-width.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).
