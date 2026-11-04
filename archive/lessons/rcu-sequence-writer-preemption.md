# Sequence publication needed a non-sleeping writer on PREEMPT_RT

An RCU reader that retries a sequence can fail to make progress if the publication writer can be preempted in the wrong context. Locking assumptions must hold for the configured Linux execution model.

## What happened

The [July 27 parent-filter implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) records independent review correcting a PREEMPT_RT sequence-counter issue. The [design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md) uses a raw spinlock and associated sequence counter only around counter, hash and scope-pointer publication; allocation, path-reference changes and RCU waits remain outside. Kernel `8fd1fb52fa8d91519424285ec9d24b26314c2cfc` passed the recorded KVM Phase 1 and semantic suites at `results/phase1/20260727T-parent-fast-path-8fd1fb52f-phase1/` and `...-semantic/`. The report supplies no PREEMPT_RT stress run or observed deadlock, so this remains a review-identified context hazard with scoped regression evidence.

The [July 27 implementation](https://github.com/eunomia-bpf/ebpfos/blob/205e73af/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) names `seqcount_raw_spinlock_t` and separates two responsibilities: the scope mutex serializes lifecycle updates, while the raw spinlock covers only counters, hash entries, scope-pointer and direct-active-state publication. The [July 27 design](https://github.com/eunomia-bpf/ebpfos/blob/205e73af/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md) keeps allocation, path-reference changes and grace-period waits outside that section, and retains removed scope storage until RCU readers finish. Readers retry if the sequence changes. Thus one short publication must keep the negative filter consistent with the authoritative scope without placing blocking lifecycle work in the RCU walk. This explains the repair's context and data dependencies; neither document reports a PREEMPT_RT-configured guest control.

## Root cause

The review found publication needed a writer contract compatible with non-sleeping RCU readers on PREEMPT_RT. The precise original lock failure is not detailed; assuming a particular observed hang would be inference.

## Options and trade-offs

A short raw-spinlock publication section preserves non-sleeping readers while requiring strict separation from allocation and grace-period waits. A sleeping lock simplifies mutation but cannot cover an RCU-walk fast path. Taking references and leaving RCU can simplify lifetime at lookup cost. Extending the raw section over allocation or a grace-period wait would violate the stated non-sleeping publication contract; splitting related pointer/counter updates without retry protection risks inconsistent negative filtering. These alternatives follow from the [July 27 design](https://github.com/eunomia-bpf/ebpfos/blob/205e73af/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md); their individual performance costs were not measured. These choices preserve Linux only when source scheduling and lock context are retained; verifier acceptance alone does not prove progress, and the historical preflight does not measure current performance.

## Decision and rule location

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns actual safety and honest scope; [design Safety and Execution](../../docs/design.md) owns compiled context, lifetime and replacement. The namei implementation was retired; this record supplies no present stock compiler completion.

## Notice it early

Check writer preemption and reader execution context together. Keep blocking work outside raw publication sections and test the actual configured lock model.


## A latch reader completes inside its paused writer's NMI, 2026-10-11

The [latched-tree prototype](../../experiments/proto/archive/native-abi/latch-tree-nmi-reader/analysis.md)
uses Linux's actual header reader and per-copy insertion/erasure on private
trees in native KVM. A targeted APIC NMI interrupts the writer at six latch
boundaries. All 2,016 bounded-step comparisons in 672 actual NMIs match the
source answer and visited-node order; 4,992 pending returns preserve context
and withhold the result until validation. A 24-byte native cursor retains
the node, candidate, full sequence and phase, with root/key and caller
context outside it. One-action lookups need at most 15 calls in this grid.

Odd has a different meaning from an ordinary sequence counter: it selects
the stable copy 1. In 224 NMIs a wrong ordinary odd-wait diagnostic sees odd
through all 64 polls while the correct lookup completes. No unbounded wrong
wait or actual deadlock is run. The interrupted writer cannot advance on
that CPU until NMI return; converting latch selection into an ordinary wait
would create this dependency. Selecting the other valid copy changes 40
NMI answers. Thus the reader/writer context question includes which precise
sequence protocol the source uses, not merely whether a writer is paused.

A separate staged update advances the full sequence by two after the old
candidate is found. Parity stays the same. All 24 correct readers retry
once and match a fresh source lookup; parity-only validation accepts a
wrong old answer in all 24. Keep copy selection and full-counter validation
distinct across a compiler cut. Each tested chain finishes within its NMI;
these calls do not authorize leaving RCU, sleeping or yielding that lookup.

Raw: `results/proto-latch-tree-nmi-reader-20261011/`, with seven adjacent
CSVs. The selected cached WK `bpf_ksym_find` remains rejected for an infinite
loop; this run makes no fresh BPF load or execution and installs no compiler
rule. Private exact-key trees isolate the common latch protocol, not live
symbol registration, arbitrary SMP interleavings or reclamation. Under
[Design P3/P4/P7](../../docs/design.md), a generic cut still needs admitted typed
state, lifetime/order preservation and the actual caller's context.
