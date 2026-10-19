# RQ2: call costs across the witnessed functions

The measurement scope is every original function with a positive compiled-entry
witness in the linked-function ledger at the start of this study: **266 names**.
[The frozen scope](scale-scope.csv) retains their source modules and preceding
execution evidence. This is a union across scoped images, not a claim that all
266 functions were active together. The existing small timing studies remain
historical results; their numbers are not new measurements for this scope.

Measurement is in progress. Each real-entry comparison must use the same original
implementation and image in its native and compiled arms, the same workload
inputs, and CLOCK_MONOTONIC (including bpf_ktime_get_ns in removable probes).
Sampled windows retain counts, input classes, CPU, migration, pairing failures
and context-switch observations. Calls that never return cannot supply a
completed entry/return duration; they stay visible instead of receiving a
fabricated zero cost. Workload comparisons use separately booted native runs.

Complete BusyBox scripts, file operations, pipes and process creation are
priced with probes detached as well as in diagnostic observed runs. The
observed/unobserved difference describes measurement disturbance and is not
subtracted from individual call times. Loaded copies and reversed run orders
retain placement and shared-host variation. Static instruction/check/call/loop
counts can explain plausible costs but cannot alone establish causal timing
attribution. No source semantics, checks, authority or verifier budget changes
are part of this experiment. Only the selected witnessed-function cut is
compiled or loaded; no whole-image batch is run.

The timing transport now passes a four-function pilot in four separate real
KVM boots: native and compiled, each with and without probes. All four bodies
load, bind and restore; all 24 complete workload windows return success and
their checked outputs agree. The corrected observer retains 667 call samples.
Three functions have common sampled scalar/NULL-state classes; arch_align_stack
has none because stack addresses and randomized results differ. Its cost stays
blank. This validates the measurement path, **not the 266-function objective**.
[Pilot counts](scale-pilot/scale-summary.csv),
[per-function coverage](scale-pilot/scale-functions.csv),
[workloads](scale-pilot/scale-workload-ratios.csv).

Raw: `results/u-overhead-scale-20261019/pilot-v2/`, including actual commands,
compressed serial/export output, code bytes, entry journals, samples and the
consumed source/input archives. The initial four-boot diagnostic remains at
`results/u-overhead-scale-20261019/pilot/`: its reader compared unused upper
register bits for narrow C values and undefined void-return registers.
The corrected reader masks to the native BTF scalar widths and omits void
return bits. It reads arguments before the entry timestamp and records
NULL/non-NULL for pointers; it does not equate pointee state. CPU, workload,
window, logical argument words, result and context-switch status define each
comparison class. The table takes the median of the matched class medians,
with equal class weighting; it is not a population-weighted mean or an
isolated binding price. Probes include unrelated activity in marked windows.

Pilot image: L1 Linux 7.1.8, aa8331b8475b, four CPUs/4GiB, the approved verifier
extensions, unchanged one-million instruction limit and inherited 2,048
subprogram ceiling (upstream 256). LLVM18.1.3 emits BPFv4 bodies and BPFv3
manager/probes. These are partial-kernel measurements on L1, not a complete
compiled kernel or an unmodified upstream verifier. No annotations are added.
