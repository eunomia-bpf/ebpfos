# Real helper work in the largest new timing gaps

Four separate native/compiled KVM boots pass 96 checked workload windows with
all 23 original bindings active and restored. Only proc_tgid_stat and
vmstat_cpu_down_prep, and their actual helpers do_task_stat and
__cancel_work_sync, are observed. Twenty-four completed call-tree records have
exactly one helper call each, zero observer recursion losses, and helper intervals
entirely within their parent intervals. Both timestamps use the same monotonic
clock. [Every record](scale-boundary-samples.csv),
[root-specific summaries](scale-boundary-summary.csv),
[workload windows](scale-workloads.csv).

| Root | Repeat | Native parent/helper ns | Compiled parent/helper ns |
|---|---|---:|---:|
| proc_tgid_stat | 0 | 7,700 / 6,240 | 9,470 / 6,880 |
| proc_tgid_stat | 1 | 6,280 / 4,770 | 6,430 / 5,020 |
| vmstat_cpu_down_prep | 0 | 3,430 / 1,700 | 5,051 / 1,590 |
| vmstat_cpu_down_prep | 1 | 4,590 / 2,830 | 4,270 / 1,920 |

Each cell is a median of three calls, not a population bound. proc_tgid_stat's
observed time outside its helper has native/compiled medians 1,480/2,590 ns in
repeat 0 and 1,520/1,470 ns in repeat 1. This residual includes probes and runtime
work; it is not a binding-only price. A native 128,393 ns outlier spends 126,643 ns
in do_task_stat, while a compiled 44,001 ns CPU-offline outlier has 42,411 ns
outside __cancel_work_sync. Neither outlier supports charging a fixed per-call
compiler tax. The separate [ordinary comparison](../scale-arrivals/analysis.md)
retains the largest coarse-class gaps and actual root code growth/check counts;
these call-tree measurements do not retroactively explain every earlier span.

The first summary accidentally grouped the two roots together by helper-call
count. The report now includes the root function in its grouping key; separate
functions no longer acquire a mixed median. All 16 report CSVs reproduce exactly,
the eight root/repeat/form groups are distinct, and all 14 report controls pass.
[Readback](readback.csv). No source annotation, compiler rule, native registration
or verifier limit changes. These four boots add 96 passing windows to the main
comparison/diagnostic total: 44 boots/948 windows, excluding pilots/admissions and
refused task-context attempts. Coverage remains 185/266 common-class functions.

Raw evidence is `results/u-overhead-arrivals-20261019/boundary/`, including exact
inputs/source archives, commands, checked outputs, call records and serial logs,
all compressed. The source bodies and permissions are the ordinary comparison's
`derived-inputs.zip`; the canonical image/BTF/IR are referenced in place.
