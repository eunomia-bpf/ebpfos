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

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns actual safety and honest scope; [design Safety and Execution](../design.md) owns compiled context, lifetime and replacement. The namei implementation was retired; this record supplies no present stock compiler completion.

## Notice it early

Check writer preemption and reader execution context together. Keep blocking work outside raw publication sections and test the actual configured lock model.
