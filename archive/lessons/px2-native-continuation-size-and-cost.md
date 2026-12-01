# Native continuation cost depends on work and loop organization

A continuation introduces calls, state saves and changed loop structure. Choosing its size from call count alone can worsen performance, and a native cost control cannot predict stock-verifier acceptance or eBPF runtime cost.

## What happened

On 2026-10-10 [620f1ed99](https://github.com/eunomia-bpf/ebpfos/commit/620f1ed99c90dfc2d561876ef8dac2a5e0974f10) published this Clang 18.1.3, no-LTO measurement on canonical Linux 7.1.8 #10, AMD EPYC 7R12, one-vCPU/2-GiB KVM.

The [native record-loop prototype](../experiments/proto/archive/loops/native-record-loop-reentry/README.md)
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

## Root cause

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

## Options and trade-offs

One-visit steps expose frequent resumable boundaries at extra calls and state traffic. Larger steps amortize that work but postpone returns and increase the work inside each verification unit; this native experiment measures only the first cost. An uninterrupted loop avoids reentry but the earlier BPF shape reached the stock work limit at 44 visits. Moving work into a native helper would abandon the all-eBPF design. A faithful C++ compiler must retain live source state and context across emitted steps, then test their stock admission and actual compiled runtime cost. The 24-byte arithmetic fixture does not establish the needed lock, IRQ, RCU or fault obligations. [Design Execution and Performance](../../docs/design.md) permits resumable compiled steps and requires measured costs rather than an assumed universal optimum.

## Notice it early

Use a direct-call control to separate continuation work from userspace entry
transport, then measure the actual compiled runtime and its context obligations.
Retain all workloads rather than selecting the fastest step size as a general
rule. The first guest failed before userspace because copied BusyBox lacked
executable permission; packaging was corrected without rebuilding the benchmark.
Its panic, runner and exact failed initramfs remain in the report's raw path.

## Decision and rule location

[Design Execution and Performance](../../docs/design.md) own faithful resumable steps
and measured runtime cost; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence.
The [native prototype](../experiments/proto/archive/loops/native-record-loop-reentry/README.md) supplies this bounded comparison; it implements no product continuation strategy. Keep paired medians, negative differences, complete workloads and code organization rather than promoting one step size to a rule.

## Related lessons

[Syscall-driven re-entry had transport/context limits](bounded-step-context-and-cost.md),
[static pointer dispatch exhausted work at eleven groups](px2-static-dispatch-hits-work-limit-at-eleventh-group.md#px2-static-pointer-dispatch-eleventh-group-limit),
[byte restoration lost executable modes](cached-output-lost-executable-mode.md).
