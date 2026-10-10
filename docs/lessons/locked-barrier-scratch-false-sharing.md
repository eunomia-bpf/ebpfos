# Value-preserving barrier scratch can still cause cache-line contention

The [barrier-scratch prototype](../../experiments/proto/barrier-scratch-contention/README.md)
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

Inference: the larger shared/adjacent cost is consistent with cache-line
ownership traffic, including false sharing between distinct words. A
sequential value check misses it because every atomic preserves the value.
The scratch address is consequently part of a proposed barrier's performance
contract, even when its value is irrelevant.

One shared word is simple but adds contention. One slot per CPU needs actual
cache-line separation and a context/lifetime argument; this experiment used
an indexed array and pinned workers, not Linux per-CPU storage. A stack-local
operation merits its own compiler/admission and nested-entry control. None
of these costs establishes memory-ordering fidelity or permits extra field
writes: [Design P4/P6](../design.md) retains those separate obligations.

Evidence: compressed `results/px3-barrier-scratch-20261010-02/`, including
per-worker timestamps, unchanged values and exact stock JIT bytes. The timing
includes invocation and result accounting and is not isolated barrier latency.
Related: [ordering controls](litmus-negative-controls-and-start.md),
[per-CPU identity](percpu-pointer-cpu-identity.md),
[backend ordering support](llvm18-acquire-release-selection.md).
