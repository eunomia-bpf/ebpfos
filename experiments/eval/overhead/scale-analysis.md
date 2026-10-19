# RQ2: call costs across the witnessed functions

The measurement scope is every original function with a positive compiled-entry
witness in the linked-function ledger at the start of this study: **266 names**.
[The frozen scope](scale-scope.csv) retains their source modules and preceding
execution evidence. This is a union across scoped images, not a claim that all
266 functions were active together. The existing small timing studies remain
historical results; their numbers are not new measurements for this scope.

Measurement is in progress. No new per-call or workload timing is claimed by
this scope record. Each real-entry comparison must use the same original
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
