# Isolated scheduler and TLB entry measurements

The four-boot pilot captures ten common non-suspended real-entry input classes
for account_system_time. Its 59 native and 27 compiled retained samples have
class medians 290/285 ns; these include probes and do not establish an ordinary
call speedup. All 40 windows pass, all three bindings activate/restore and all
observer loss counters are zero. [Pilot counts](pilot-summary.csv),
[function results](pilot-functions.csv), [entry counters](pilot-counter-totals.csv),
[checked workloads](pilot-workloads.csv), [ratios](pilot-workload-ratios.csv).

Only account_system_time, need_active_balance and __flush_tlb_all are replaced;
their callers remain native. Earlier broader protocols recorded native
account_system_time calls but no compiled calls. [Prior counts](prior-entry-counts.csv).
This narrower replacement set recovers actual compiled entry observations.
Inlined copies in compiled callers are a possible explanation; these experiments
do not isolate that cause. They use a separate profile and do not pool its
prices with broader replacement sets.

The C++ workload adds 128 loads, checked executions and closes of two-instruction
BPF syscall programs, and four CPU workers with checked arithmetic results.
One worker alternates between CPU 0 and all four CPUs during 64 computation
phases; all children must exit successfully. The existing eight BusyBox, file,
pipe, process, memory, syscall, device and performance jobs also run. Native
Linux boots separately with the same client and inputs. One monotonic clock is
checked against the TSC clocksource before and after every boot.

need_active_balance completes 14 native and four compiled observations, but
none share workload/window/CPU/argument class: no price is assigned.
__flush_tlb_all has no timed entry observations in either arm, despite the
program-load job: an active binding is not an executed call. The image has no
kprobe support; its reserved scheduler-clock entry sites cannot be measured
by inventing a missing probe. Scalar arguments and pointer NULL states match;
mutable kernel objects and allocation history do not. Source annotations: **0**.

Raw pilot sources, binaries, authority tables, commands, clocks, compressed KVM
serial and results are under
`results/u-overhead-isolated-core-20261019/pilot/`; its three-function manifest is
in the parent. Prepared IR remains in
`results/u-overhead-scale-20261019/derived-ir.zip`. Canonical whole IR, BTF and
images are referenced in place. A longer comparison in both run orders follows
this pilot; none of its results is claimed here yet. This is a partial-kernel
measurement, with no compiler/verifier/budget or native-registration changes.
