# Two visits per iteration admitted a branch walk at greater code and stack cost

Grouping loop visits can buy stock admission while increasing code, stack
and some verification costs. Counting fewer source iterations as an
unqualified improvement hides these separate objectives and changes in
generated addressing. [Paired fixture](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/README.md).

## What happened

On 2026-10-10, [556ebcd4](https://github.com/eunomia-bpf/ebpfos/commit/556ebcd41a028a78e11f2925a925981f1f4deca9)
published the one/two-visit comparison below.

The [paired-visit prototype](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/README.md)
compares one-visit countdowns with two-visit groups and an odd final visit at
guarded bounds 31, 32 and 33. Both source forms preserve ordered circular
record visits, command reads and volatile recurrence writes. A single real
KVM guest uses stock verifier/JIT/budgets unchanged, Clang 18.1.3/LLVM 18
BPF v3 output and Linux 7.1.8 #10, built October 6, 2026. Native variants
execute separately; the experiment changes no product or kernel code.

[Admission data](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/admission.csv)
show all three grouped forms admit: 465,226 processed instructions at bound
31 and 484,609 at both 32 and 33. One-visit controls admit at 31/32 with
359,921/658,361, but bound 33 stops at 1,000,001 against the 1,000,000
work limit, reporting `BPF program is too large` and -7/E2BIG. Grouping
therefore adds 105,305 processed instructions at 31 while removing 173,752
at 32. Peak states rise by 308/270 in those completed comparisons.
The rejected control's counters are stopped work, not completion costs.

Grouping grows the entry from 536 to 1,336 ELF bytes and from 67 to 167
BPF slots, with 24 direct call sites instead of eight. Admitted program JIT
text grows from 3,872 to 4,330 bytes, entirely in the entry (328 to 786).
The entry frame grows from zero to 32 bytes, with four static stack loads
and four stores. Shared recurrence bodies still occur once each, and their
eight frames remain zero bytes. Executed recurrence calls per input stay
the same despite tripling static dispatch sites. Native entries grow from
289 to 697 bytes; no cycles or re-entry costs were measured.

The [loop extract](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/loop-code.csv)
shows an advancing command pointer in the control and a 32-bit ordinal
advanced by two with rebuilt command addresses in grouped code. A 64-bit
group countdown survives, together with two loop dispatches and the odd
tail dispatch. The final tail command read remains volatile, even though
its unobserved cursor update loses the direction branch. Guard selection,
addressing, live values, dispatch copies and spills change together; totals
do not establish which state-pruning decision causes admission.

Grouped 32/33 entries differ only in the bound-immediate byte at offset 68,
with identical relocation records and stock statistics. This is read-only
inspection of ordinary compiler output, not bytecode rewriting or a claim
of loaded/JIT byte equality. Successful logs contain only final statistics.
The rejected one-visit trace retains a bounded remaining count.

All 2,624 admitted BPF checks and 3,168 native checks match the independent
oracle, including empty and one-visit paths. Only valid guarded counts
execute; final snapshots do not prove every intermediate write or Linux
behavior. Fewer iterations need not mean lower verification work or fewer
states. Grouping bought admission here with more code and stack; it supplies
no general cutoff, generic Linux lowering, runtime speedup or WK gain.

Raw: `results/proto-bpf-loop-paired-command-visits-20261010/`, including
compressed sources, compiler output, KVM serial/guest archive, full stock
logs, public code dumps and generated-work archive. The cited README
analyzes this run and adjacent CSVs retain its small key data. Compressed
raw remains; archived uncompressed work retires only after publication.
No whole-image batch or canonical input copy.

## Root cause

The compiler changes more than the iteration count: group guards, command
addressing, ordinal width, three dispatches and live-value spills all differ.
The completed data establish admission and work differences; assigning
them to one pruning decision would be an inference unsupported by the
statistics-only successful logs. [Loop/code inspection](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/loop-code.csv),
[analysis](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/README.md).

## Options and trade-offs

One visit retains smaller entries and zero-byte frames, and processes less
verifier work at bound 31; at 33 it exhausts the unchanged budget. Two visits
preserve the fixture's source order and odd tail and admit 33, at 800 extra
ELF bytes, 458 extra JIT bytes and a 32-byte frame. At 32 the paired form
reduces processed work, but both completed comparisons increase peak states.
The source guard is the workload definition, not a proposed Linux cap.
[Admission, code and state costs](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/README.md).

General grouping would require preserving every Linux effect, context and
odd-path condition, at compiler effort and code-growth costs. Arbitrary
unrolling, changing budgets or removing command reads would not preserve
this comparison. Runtime performance and bounded-step reentry were not
measured; lower verifier work is not CPU speed. These distinctions fit
[design P3/P4/P6/P7 and Execution](../../docs/design.md).

## Decision and rule location

No generic product lowering or WK gain is claimed. The [prototype and CSVs](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/README.md)
retain the bounded result. [Design Verification and Performance](../../docs/design.md)
and [implementation.md](../../docs/implementation.md) require source fidelity,
unchanged stock limits and real containing-run evidence before adoption.

## Notice it early

Measure completed verifier work, peak states, code and frames separately.
Exercise zero, one and odd visits; inspect retained volatile tail reads,
static call sites versus executed calls and address induction. Report
stopped controls without subtracting their counters as completed costs.
The [code extract](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/code.csv)
and [proof delta](../../experiments/proto/archive/loops/bpf-loop-paired-command-visits/proof-delta.csv)
make those trade-offs visible here.

## Related lessons

[Derived ordinal](px2-derived-ordinal-restores-pointer-progress.md), [countdown work](px2-countdown-walk-verification-work.md),
[paired odd placement](px2-paired-odd-placement.md), [eight-step sharing](px2-eight-step-sharing-break-even.md).
