# Isolated scheduler and TLB entry measurements

The repeated comparison adds two common non-suspended body measurements:
account_system_time (38 matched classes) and need_active_balance (five). Eight
separate native/compiled KVM boots pass all 240 checked windows in both run
orders; all three bindings activate and restore. There are 569 retained samples
and zero observer losses. [Counts](scale-summary.csv),
[per-function results](scale-functions.csv), [repeat results](scale-function-repeats.csv),
[entry counters](scale-counter-totals.csv). Overall coverage becomes 194/266
common body comparisons, 198 compiled samples and 207 active bindings across
separate protocols. Two further functions have suspended-only spans, for 196
with some matching observed span. RQ2 remains incomplete.

account_system_time has repeat medians native/compiled 140/140 and 135/180 ns;
need_active_balance has 160/335 and 655/785 ns. Combining class medians within
this protocol gives 140/165 and 300/335 ns respectively. The latter's five classes
are sparse; neither these summaries nor the favorable pilot is a fixed overhead
bound. Every repeat and retained distribution remains visible.

Actual account_system_time roots grow 22→62 instructions and 90→242 bytes,
with two→four conditional branches and seven added pushes/pops. Native code
uses a conditional tail jump to account_guest_time; compiled code uses an
in-object call. It has no explicit NULL guards, native call boundaries, loop
checks or generated loop state. need_active_balance grows 70→351 instructions
and 275→1,391 bytes, 11→49 conditional branches and twelve explicit NULL guards.
Its seven compiled native call sites comprise two scheduler-policy calls,
three per-CPU address helpers and two CPU runqueue address helpers. Neither
root contains generated loop state or a JIT loop-check call. These are static
sites, not dynamic call counts. [Code counts](scale-code-counts.csv),
[decoded edges](scale-code-edges.csv). This locates check, boundary and code
generation work without assigning an unmeasured number of nanoseconds to each.

The ten workloads run three times per boot, with all native/compiled output
hashes equal. Ordinary boots have no call probes; observed body spans include
them and exclude the entry binding jump. Ordinary compiled/native ratios span
0.935–1.004 for BusyBox, 1.061–1.074 for files, 1.046–1.111 for pipes and
0.914–1.012 for process creation. The new CPU-affinity job is 0.993–1.000.
Other jobs retain substantial variation: the program-load ratio changes
0.919→0.191 and the syscall mixture changes 1.063→2.140. These shared-host
observations are not speedup claims. [Every window](scale-workloads.csv),
[whole-job ratios](scale-workload-ratios.csv), [probe disturbance](scale-observer-cost.csv).

__flush_tlb_all still has zero timed entries in both forms. Seventy-two names
lack common non-suspended classes: 59 inactive, nine active without completed
samples and four without common classes. Two of the four have suspended-only
spans; thus 70 lack any matched span. [Per-protocol stops](remaining-stops.csv)
retain actual compiler, layout, load and entry refusals. An active/unobserved
function receives no cost estimate. All fourteen report tables and both code
tables replay byte-for-byte; all earlier coverage price columns are unchanged.
Eighteen distinct report controls and three experiments CRC checks pass.
[Readback](readback.csv). Main comparisons/diagnostics now total 84 KVM boots and
1,380 checked windows; pilots, admission and refused attempts stay separate.

The preceding four-boot pilot captures ten common non-suspended real-entry input classes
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
images are referenced in place. The repeated comparison is under `primary/` at that same raw root.
`report-inputs.zip` freezes report modules, the manifest and decoded native/JIT
text. This is a partial-kernel measurement, with no compiler/verifier/budget or
native-registration changes.
