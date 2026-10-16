# Overhead: real calls and fixed-work applications

Raw: `results/ev-eval-20261016-01/`. Separate native and compiled KVM guests
use the identical image and actual TSC, four vCPUs and 2 GiB. Two more guests
repeat with the same removable entry/exit observers. [Every observed call
distribution](per-call.csv), [sampling and exclusions](sampling.csv),
[all workload groups](workloads.csv). No outlier or negative difference is
discarded. Quantiles use the nearest rank; native groups have eight workload
samples and each compiled version has four. Maxima of four samples are not
workload p99 estimates.

Ordinary execution, without source-call observers:

| Fixed workload | Native median | Older compiled median | Optimized compiled median |
|---|---:|---:|---:|
| BusyBox hotplug/file/process/signal block | 562.60 ms | 559.98 ms (0.995x) | 566.82 ms (1.007x) |
| Eight RR workers and checked integer sums | 7.55 ms | 7.38 ms (0.978x) | 7.94 ms (1.052x) |
| 100,000 getpid + 10,000 pipe pairs | 9.36 ms | 9.67 ms (1.034x) | 9.77 ms (1.044x) |

Each measurement includes a userspace process launch and checks. The BusyBox
block includes RR workers as well as CPU3 offline/online; the separate worker
and syscall rows time only their respective commands. All 32 outputs per
workload match native exactly. The periodic heartbeat runs in every guest;
“without observers” means source-call timing instrumentation is detached.

The instrumented guests record **54,084** source call spans across 15
scheduler originals. Examples: `cputime_adjust` medians native/first/second
80/110/110 ns; `vruntime_eligible` 40/60/60 ns; `sd_degenerate` 40/40/40 ns.
Across matching rows median differences range from -390 to +265.5 ns.
`sched_cpu_starting` has only four samples per compiled version, so its
tail is unresolved. Large retained outliers include 916,610 ns on native
`arch_cpu_idle_exit` and 163,373 ns on second-version `vruntime_eligible`.

These spans include the function body, children and observer perturbation;
they are not the isolated cost of a direct jump. Native and compiled entries
have different dynamic state and may use different inlining/call shapes.
Instrumentation changes BusyBox medians to 621/665/771 ms and worker medians
to 17.1/21.4/20.1 ms. That effect is why instrumented workloads cannot stand
in for ordinary execution. The first 2,048 spans per CPU/function/version
are retained: native omits 37,736 later spans and compiled omits 22,407.
Unpaired, migrated, context-switched and lost entries are separately retained;
observer recursion-miss readbacks are zero. These are bounded windows.

The small end-to-end ratios are encouraging diagnostics, but one guest per
arm on a shared host and unmatched source inputs do not establish a few-ns
bound or causal speedup. Next experiment: independent alternating guest
repetitions and same-input per-function differentials for the largest gaps,
using the compiler/native code comparison to select changes.
