# Per-call cost of the current complete-source memory body

Two native/compiled pairs now time the EV16 complete-source original body,
using the exact retained image in both arms. On shared populated anon_vma
pointers, native and unchanged compiled code both return true:

| Merge direction | Native median | Compiled median | Difference | Native p99, two pairs | Compiled p99 |
|---|---:|---:|---:|---:|---:|
| Previous VMA | 30 ns | 40 ns | +10 ns | 60 / 50 ns | 70 ns |
| Next VMA | 30 ns | 30 ns | 0 ns | 30 / 30 ns | 40 ns |

[Matched comparisons](current-state-comparisons.csv), [all state distributions](current-state-spans.csv),
[exclusions](current-state-exclusions.csv). Each comparison cell has 2,048
reservoir samples per guest. Guest order reverses. Logical branch inputs and
results match; object bytes and allocation histories are not identical.

The removable fentry/fexit observer reads input relations before the entry
timestamp, warming fields the function reads. It timestamps exit before
bookkeeping; tracing machinery remains in the span. Most values have roughly
10 ns steps. No observer subtraction or claim of zero production overhead
follows from equal medians. Spans crossing a task context switch are excluded;
these p99 values do not bound interrupted-call latency. Sampled maxima remain in the distribution
CSV and are not whole-run maxima. The revised policy returns false on the
shared state and has 50 ns medians: it avoids downstream work rather than
speeding up this predicate.

Separate ordinary guests run BusyBox and simple OS benchmarks without that
observer. Across both policies and both pairs, ratios to same-image native are
BusyBox 1.015–1.083x, accounting 0.998–1.011x,
round-robin 1.011–1.456x and pipe 1.039–1.121x.
[Every workload and sample count](current-state-ratios.csv), [raw job rows](current-state-workloads.csv).
These are one-entry whole-command costs, with substantial worker-test spread
on the shared host; no particular scheduling or cache cause is established.
They cannot replace the earlier 272-entry cohort's overhead results.

Observed memory commands take 1.34–1.62x their ordinary copies, including
independent-guest and run variation. This large measurement disturbance is
retained, not subtracted from the nanosecond spans.
[Observed/ordinary comparisons](current-state-observer-cost.csv).
Unchanged verified protection-loop cost is 2,167.440/2,260.078 ns per pair,
versus native 2,084.390/2,063.611 ns; revised code costs 892.635/919.158 ns.
These loop timings exclude setup, teardown and fork follow-ups. The complete
commands, including those operations, are in the job matrix.

The original/revised roots remain 508/720 JIT bytes and process 220/279
verifier instructions. Static root counts from the prior
[code inspection](native-oracle-code.csv) remain 171/229 instructions and
13/16 read-helper calls, versus zero calls in native. This is not a new code
optimization or an all-entry per-call result.

Raw: `results/ev-eval-20261016-18/`. Eight serial KVM guests use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0 builds the C workload. The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged. This is partial native Linux with one compiled memory entry, not a whole eBPF kernel. No verifier semantics, budget, JIT or write authority changes.
