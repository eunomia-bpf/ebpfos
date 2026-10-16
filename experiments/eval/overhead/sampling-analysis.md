# Startup samples hid the expensive accounting path

Raw: `results/ev-eval-20261016-02/observed/` and `reservoir/`. Each contains
separate native/compiled KVM guests with the same 185-entry set and workloads.
The first keeps RT's original first-2,048 spans per CPU/function/version. The
second uses an evaluation observer derived from the same entry/exit pairing,
CPU, interrupt-context and task-switch checks, replacing only sample retention
with a per-CPU reservoir over the complete run. [Both cost tables](accounting-per-call.csv),
[all totals and exclusions](accounting-sampling.csv), [observer source](reservoir.bpf.c).

| Sampling | Native median / p99 | Unchanged compiled | Optimized compiled |
|---|---:|---:|---:|
| First-window prefix | 40 / 440 ns | 40 / 540 ns | 40 / 450 ns |
| Full-run reservoir | 40 / 150 ns | 240 / 310 ns | 40 / 60 ns |

The prefix has 2,072/2,080/2,088 native/old/new samples; the reservoir has
2,096/2,072/2,064. These include the small contributions from other CPUs,
not just CPU0's 2,048-slot reservoir. The full observed guests retain 56,493
prefix spans and 53,962 reservoir spans across all selected functions. All
observer recursion-miss readbacks are zero. Large maxima remain in the CSVs.

Source readback explains the blind spot: `cputime_adjust` can return without
division while accounting is unchanged or user/system time is still zero.
The getrusage process starts with little user CPU time; later it exercises
the weighted arithmetic. A fixed startup window therefore need not represent
the expensive path that dominates later workload cost. The ordinary benchmark
already showed a 20.2–31.6% improvement in three independent guests; the prefix
40/40-ns medians could not explain it. The reservoir's later samples expose
the expected arithmetic cost, while the source guard preserves the wide case.
The exact branch frequency is not measured.

Reservoir retention draws a 32-bit pseudorandom index modulo the observed
count. Counts here are below 2^32; this finite sample is not an exhaustive
tail or an exact unbiased global estimator. Samples are kept separately per
CPU, so combining them is also not a call-count-weighted all-CPU percentile.
The helper and observer perturb the path, and most calls in this benchmark
are on CPU0. These are instrumented whole-function spans, not isolated jump
costs or a guarantee for every input. Reservoir workload timing is reported
separately; the primary benefit uses the ordinary guests without source
observers. No original prefix result or outlier is overwritten.

Next measurements should choose the sampling window from the scientific
question: use all intervals for end-to-end cost, retain phase and CPU totals,
and sample across the steady workload when startup behavior differs. A zero
or unchanged prefix median is not evidence that an optimization has no effect.
