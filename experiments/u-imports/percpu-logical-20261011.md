# Original-layout GS logical effects — 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Generic GS AND/OR/XOR, 8/16/32/64 bits, ZF/SF, exact source field authority | **None measured; WK pending.** `raise_ktimers_thread` and `hrtimer_run_queues` now compile. Their complete objects stop at unresolved callees before verification. | **1,024/1,024** records match separate native Linux, including narrow masks, flags and neighboring bytes. |

Kernel **a79e8e343** is pushed to the pinned `ebpfos/v7.1.8` ref before the
parent gitlink. Each effect emits one GS logical memory instruction, with
source-width ZF/SF and the existing field/value/lifetime checks.
**60 valid forms / 17 required refusals**, including all four read-only scalar
widths and three pointer-field logical updates; **annotations 0**.

Raw: `results/u-percpu-logical-20261011/`, compressed and retained. LLVM
18.1.3/pahole 1.31; candidate image `7dabaf9b7d45`, native canonical image
`b068d04e3e74`, configuration `758a32380d2a`; limits unchanged. The candidate
includes the existing private instruction-family storage carrier, excluded
from the gitlink. Canonical IR/BTF/images were read in place. The executed
source family is a diagnostic, not execution of the timer bodies.

Both compiler arms use the same prepared units and candidate BTF. The load
driver now preserves LLVM retention-list linkage/sections. KVM exposes
unresolved `__do_trace_softirq_raise` / `_raw_spin_lock_irqsave`, without a
verifier verdict. Scalar writes still reject `rdonly_mem`. Earlier build,
narrow-MC and kernel-ref corrections are retained in raw and the existing lessons.

[Every verifier message](percpu-logical-20261011-verdicts.csv),
[selected compilation/load stages](percpu-logical-20261011-selected.csv),
[paired compiler baseline](percpu-logical-20261011-baseline.csv),
[native comparisons](percpu-logical-20261011-differential.csv),
[37 host diagnostics](percpu-logical-20261011-host.csv),
[actual identities](percpu-logical-20261011-identities.csv).
