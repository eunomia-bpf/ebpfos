# Value-preserving barrier scratch can still cause cache-line contention

A value-preserving locked operation still obtains ownership of the cache line it writes. Shared or adjacent scratch locations can therefore impose contention that a sequential value oracle does not observe.

## What happened

[f3c57650](https://github.com/eunomia-bpf/ebpfos/commit/f3c57650), the [barrier-scratch prototype](../../experiments/proto/archive/performance/barrier-scratch-contention/analysis.md),
measured native and stock-JIT locked OR-zero on 2026-10-10, in separate
four-vCPU KVM guests. All 21 million operations preserved nine initialized
values. The compiled component had 19 instructions and 98 JIT bytes;
exported native/JIT disassembly retained the locked instruction.

With four pinned workers, median ns per worker operation were 50.612 native
and 53.441 compiled for one shared word; 49.414 and 60.647 for adjacent
distinct words; and 6.170 and 13.863 for 64-byte spacing. Actual storage bases
were 64-byte aligned and the host reports 64-byte coherency lines. One-worker
costs varied little by placement, especially in the compiled run. Seven
rotated rounds and overlapping four-worker intervals support the observed
placement comparison; they do not control host CPU topology or scheduling.

## Root cause

Inference: the larger shared/adjacent cost is consistent with cache-line
ownership traffic, including false sharing between distinct words. A
sequential value check misses it because every atomic preserves the value.
The scratch address is consequently part of a proposed barrier's performance
contract, even when its value is irrelevant.

## Options and trade-offs

One shared word is simple but adds contention. One slot per CPU needs actual
cache-line separation and a context/lifetime argument; this experiment used
an indexed array and pinned workers, not Linux per-CPU storage. A stack-local
operation merits its own compiler/admission and nested-entry control. None
of these costs establishes memory-ordering fidelity or permits extra field
writes: [Design P4/P6](../../docs/design.md) retains those separate obligations.

Separate cache-line slots cost storage and require compiler/runtime ownership work. The indexed pinned-worker array is diagnostic storage, not permission to restore per-variable Linux CPU arrays. A scalar no-op result establishes neither ordering nor write authority. All variants used unchanged stock verification; measured invocation/accounting costs are not isolated instruction latency.

## Decision and rule location

[Design P4/P6](../../docs/design.md) owns source ordering, exact memory authority and measured performance. The control adopts no product barrier lowering; scratch placement and valid scope remain obligations for any proposed implementation.

## Notice it early

Compare one worker and overlapping workers with shared, adjacent and separated storage. Retain actual addresses, coherency-line information, per-worker intervals and exact emitted locked instructions along with value checks.

## Related lessons

Evidence: compressed `results/px3-barrier-scratch-20261010-02/`, including
per-worker timestamps, unchanged values and exact stock JIT bytes. The timing
includes invocation and result accounting and is not isolated barrier latency.
[Ordering controls](litmus-negative-controls-and-start.md),
[per-CPU identity](percpu-pointer-cpu-identity.md),
[backend ordering support](llvm18-acquire-release-selection.md).
