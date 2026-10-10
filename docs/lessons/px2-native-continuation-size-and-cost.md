# Native continuation cost depends on work and loop organization

## What happened

The [native record-loop prototype](../../experiments/proto/native-record-loop-reentry/README.md)
measured direct-call steps of 1/4/16/40 visits against an uninterrupted loop in
stock Linux KVM. It saved sum, cursor, index and end count in a 24-byte stack
object and used the same static pointer dispatcher and eight recurrences.
All 20,480 final-result checks and 704,016 boundary checks matched the oracle;
5,040 timing samples cover 48 workloads and 21 rotating-order trials.
Raw is `results/proto-native-record-loop-reentry-20261010/`; the analysis and
adjacent CSVs retain both guest attempts and the timing/check data.

For 44 forward visits with target-0-heavy inputs and no recurrence iterations,
one-visit steps added a paired median 518.2 userspace CPU cycles per complete
loop; 16-visit steps added 37.1. Forty-visit steps used two body entries instead
of three but added 64.1 cycles. With 112 recurrence iterations, the same step
sizes added 670.4, 180.9 and 88.2 cycles respectively. These are workload
measurements, not a universal cost per call. Some cheap larger-step workloads
show negative paired differences, retained in the extracts.

## Cause and limits

Direct calls and state stores can be amortized, but changing step size also
changes loop termination, branch behavior and the way work is divided between
entries. A smaller number of calls alone does not imply the fastest generated
loop. All four step runtimes retained actual direct calls to their steps;
there is no syscall trigger in the repeated work. The batch chooses a variant
indirectly only once, and user-only PMU counts retain no multiplex scaling.
TSC ticks are separate from CPU cycles. Fixed code placement and uncontrolled
host scheduling/frequency remain limitations; paired trial differences and
quartiles describe this run rather than establish a performance bound.

This is a native measurement. The previous grouped BPF loop's rejection at 44
motivated the question; it was not loaded or timed here. Saved arithmetic state
and bounded final snapshots do not establish arbitrary kernel continuation
under locks, IRQs, RCU, faults or concurrent effects. BPF step admission/JIT
cost and automatic Linux lowering remain unmeasured.

## Trade-offs and notice it early

Use a direct-call control to separate continuation work from userspace entry
transport, then measure the actual compiled runtime and its context obligations.
Retain all workloads rather than selecting the fastest step size as a general
rule. The first guest failed before userspace because copied BusyBox lacked
executable permission; packaging was corrected without rebuilding the benchmark.
Its panic, runner and exact failed initramfs remain in the report's raw path.

## Rule location and related lessons

[Design Execution and Performance](../design.md) own faithful resumable steps
and measured runtime cost; [AGENTS.md](../../AGENTS.md) owns execution evidence.
[Syscall-driven re-entry had transport/context limits](bounded-step-context-and-cost.md),
[static pointer dispatch exhausted work at eleven groups](px2-static-pointer-dispatch-eleventh-group-limit.md),
[byte restoration lost executable modes](cached-output-lost-executable-mode.md).
