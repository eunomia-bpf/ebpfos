# Native bounded steps for a writer-dependent core reader

Raw: `results/proto-hrtimer-retry-steps-20261011/`. Two real KVM guests,
`qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024`, each completed module
insertion, 120 cases and removal. The final cohort uses separate reader
functions; the initial inlined cohort remains as a diagnostic. The retained
native image is Linux
7.1.8-00269-gb809cfaaf37b-dirty #63, GCC 13.3.0 / binutils 2.42; its actual
version and image hash are in `guest.csv`. Images, canonical IR and BTF were
not copied. Native module building and disassembly are host diagnostics;
all reported reader observations come from KVM.

## Why this function and these cuts

The earlier [core-loop prototype](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/analysis.md)
measured the actual canonical `hrtimer_active` body: 74 BPF slots, 78
processed instructions, seven states and a stock infinite-loop rejection.
Arithmetic basic-block outlining supplied no admission. That historical
verdict is not rerun or credited as a new result here.

Linux's source has two separate cycles. `raw_read_seqcount_begin` polls an
odd sequence until the writer finishes. The outer do/while retries if the
sampled sequence changed or `timer->base` changed. Neither has a numeric
attempt bound supplied by this function. The same reader body exists in
the native image's source revision and the current kernel checkout; the
native source excerpt is retained as `native-hrtimer-active-source.c.gz`.
The image carries a `-dirty` suffix; the excerpt comes from its reported base
revision, rather than a recovered complete dirty build tree.

This experiment manually factors that read protocol into four phases:

1. Select and retain `READ_ONCE(timer->base)`.
2. Poll **that base's** sequence, retaining this phase while it is odd.
3. Read `timer->is_queued`, then the selected base's `running` only if needed.
   A true result returns immediately.
4. Run `read_seqcount_retry`, retaining its read barrier, then compare
   `timer->base` only if the sequence did not require a retry. Either retry
   returns to selection; otherwise return false.

The source-style reader retains the original nested-loop control structure
but uses the same instrumented read sites and mutation hooks. The stepped
reader runs at most its quantum of phases in one direct native call. There
is no bytecode interpreter or private verifier, and this is not a C++ product
pass. Native kernel C is a diagnostic carrier. The actual exported Linux
`hrtimer_active` is additionally called on every final stable fixture state;
it does not observe the staged intermediate states or prove their equivalence.

The first guest used the original source without `noinline`. Host disassembly
showed GCC had inlined both readers into module initialization: its 120 passing
cases tested logical phase partitions, not physical step calls. The final
source marks the two readers `noinline`. The `separate` guest executes that
module, with distinct `source_reader` and `bounded_reader` symbols in
`module-noinline-disassembly.log.gz`. All answer, event, phase and invocation
counters reproduce the initial cohort. Both raw source/module versions and
guest outputs remain, and the CSVs distinguish `separate_step_function=0/1`.
There is no timing result or inferred call cost.

## What was varied and measured

Each of ten shapes uses quanta 1/4/16 and hold values 1/17/65/257, producing
120 cases. Hold only affects the odd-wait shapes; the other shapes repeat
their stable or single-change control four times. The shape table retains
every scenario in `shapes.csv` (the table below is the final `separate` cohort):

| Shape | Final answer | Maximum step calls | First pending, later true |
|---|---:|---:|---:|
| Inactive | 0 | 4 | 0 |
| Queued | 1 | 3 | 4 |
| Running | 1 | 3 | 4 |
| Odd sequence, then inactive | 0 | 261 | 0 |
| Odd sequence, then queued | 1 | 260 | 10 |
| Odd sequence, then running | 1 | 260 | 10 |
| Base changes during odd wait | 1 | 264 | 11 |
| Sequence changes before validation | 1 | 7 | 8 |
| Base changes before validation | 1 | 7 | 8 |
| Queued before validation, with changed sequence | 1 | 3 | 4 |

Every source-style/stepped answer and event-array comparison passes in the
final 120-case cohort. Events
record selected base identity, sequence value, queued/running observations,
retry and base-comparison results, and the final answer, preserving
short-circuit reads. The largest array contains 268 events. `cases.csv`
retains each count and comparison verdict with its guest label; the arrays are compared in the
guest and are not exported as complete traces. Final stable-state calls to
Linux also agree in all 120 cases. In total there are 1,932 pending returns;
all sampled step phases preserve CPU identity and preempt count 1. The
264-call case has quantum 1, a 257-poll odd delay and a base change while
waiting. These are call/phase counts, with no cycle or latency measurements.

In the base-change-during-wait scenario, the selected old base remains odd
after `timer->base` changes to an even replacement with a running timer.
The faithful step keeps waiting on the old base. After its sequence becomes
even, the reader tests old-base activity, notices the changed base during
validation, and reselects. Reloading the base at every step would change this
read sequence. The experiment executes the faithful path, not that proposed
incorrect rewrite.

The sequence-change and base-change-before-validation scenarios first
observe inactive data, then require a retry that observes a running timer.
Saving only the earlier false observation loses those obligations. Conversely,
the last scenario returns true without validating the changed sequence,
exactly as the source's early return does. Requiring a successful validation
before every true return would change this path.

59 first-quantum calls return pending and eventually complete true. Their
raw `cap_false_negative` field counts this condition: if a caller converted
that pending result into Boolean false, those cases would be false negatives.
It is a policy comparison computed from measured first/final outputs, not
an execution claim for a capped kernel function. Even the immediately queued
and running cases can be pending with a one-phase quantum, because that call
has only selected a base. Pending therefore carries no source Boolean value.

## Scope and remaining compiler obligations

The source timer pointer, selected base pointer, 32-bit sequence and 32-bit
phase form a 24-byte logical tuple on this 64-bit guest. The source timer is
implicit in the diagnostic's containing object; a real continuation must
retain its typed reference too. The guest's `state_bytes` computes this
tuple's widths, not the size of the large instrumentation structure, emitted
BPF stack usage, padding of a future transport, or actual transported bytes.
The return channel needs three outcomes; no saved source result is needed
while waiting.

Both readers operate on private allocated objects that remain live until all
calls finish. The timer is never queued on a real kernel timer list. The hooks
apply field and sequence changes synchronously at selected reader sites;
they are deliberately staged inputs, **not Linux's concurrent writer protocol**.
The whole case runs with preemption disabled, and no quantum permits sleeping,
CPU migration, object release or reclamation. Thus the model tests reader
phase retention and these specific orderings, but establishes no legal
boundary for arbitrary live timers, concurrent memory-model proof, PREEMPT_RT
behavior, IRQ/NMI exclusion, or eventual writer progress.

The retained native configuration has neither PREEMPT_RT nor KCSAN enabled;
the diagnostic declines those configurations rather than claiming to model
their additional read-side behavior. It preserves the ordinary retry barrier
and odd-poll `cpu_relax`. The harness's 2,048-call failure cutoff is never
reached; it is not a source attempt bound or a product lowering. All input
schedules become stable by their explicitly selected mutation points.

No BPF is loaded or executed. A future generic C++ transformation still needs
typed in-place state, correct pointer origin/lifetime, retained execution
context, faithful read ordering and stock admission for its steps and runtime.
These measurements answer the reader-state question without granting any
kernel-function admission or solving those remaining obligations. They also
do not establish how often this kernel reader retries in a workload.

## Retained evidence

`native/` and `separate/` kernel logs, both serial streams, output archives
and command records, compiler/build/disassembly logs, both module binaries,
source snapshots, configuration and image compiler header are compressed
under the raw path above. Both guests succeed; the initial inlined run
is retained.
`probe.c.gz` records that initial source and `probe.noinline.c.gz` the final
source. No failed guest or host build was discarded. The expected out-of-tree
module taint is recorded;
there is no captured warning, Oops, BUG or watchdog failure. Insertion and
removal return zero. `work.tar.gz` and `publication-work.tar.gz` archive only
this prototype's scratch and symlinks without following links to shared
images. Redundant scratch retires only after this analysis and its four CSVs
(20,933 bytes total) are pushed; compressed raw remains.
