# Early boot clock differences hid loader work

A duration below the active boot clock’s resolution can appear as zero despite real work completing. Such readings cannot support a cost or speedup claim.

## What happened

On 2026-10-10 [cdb43ece](https://github.com/eunomia-bpf/ebpfos/commit/cdb43ece) recorded five KVM boot-stage admission/execution controls. At the first four stages `ktime_get_ns` measured zero for successful verifier/JIT work and invalid-pointer rejection. Readings were multiples of 4 ms (88/112/372/384 ms), with CONFIG_HZ=250. Console placed the switch to `tsc-early` after the core probe. Late-init readings were 2,982,258 ns and 35,315 ns. Evidence: `results/px3-bootstrap-loader-20261010-02/linux-console.log.gz`, saved config and [the report](../../experiments/proto/archive/native-abi/bootstrap-loader-stages/README.md). The early durations remain unresolved; admission and returned values are separate observations.

On October17 the [native-entry control/clock CSV](../../archive/experiments/eval/agent-evolution/native-entry-cost/clock-controls.csv) records successful direct `CLOCK_MONOTONIC` syscalls and advancing checked libc readings in all four KVM boots on retained aa83/4ef3 images. The earlier same-mm fixture's zero intervals used a different RAW-clock/raw-worker path; these new observations do not establish its cause or test RAW syscall availability. `CONFIG_POSIX_TIMERS=n` alone does not mean every clock ID lacks a syscall: the retained Linux `kernel/time/posix-stubs.c` explicitly keeps MONOTONIC, REALTIME and BOOTTIME. Record the clock ID, actual call interface and return value. This controller terminates on a libc clock error, and its extractor rejects nonpositive/backward primary intervals; the 30ns median empty brackets remain unsubtracted. Raw:`results/wk-native-entry-cost-20261017T095109Z/`.

## Root cause

Inference: the work completed below the early active clock’s resolution. Raw zero differences do not identify constant or negligible cost.

## Options and trade-offs

Keeping raw zero readings with unresolved cost is honest and inexpensive. A virtual-TSC interval could distinguish early work but includes VM scheduling and is not physical CPU cycles; that follow-up was unrun. Waiting for the later clock would measure another boot stage. P6 needs an appropriate timing unit/window, while P8 execution facts stay valid. No source behavior, stock semantics or product timing gate changes.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns honest execution evidence; [Design Performance](../design.md) owns measured costs. The diagnostic reports early timing as unresolved.

## Notice it early

Record active clocksource, tick rate and quantization before interpreting a zero delta. Preserve the distinction between work completed and its duration measured.

## Related lessons

[bootstrap file descriptor publication](../../archive/lessons/bootstrap-file-descriptor-publication.md), [performance attribution](../../archive/lessons/performance-attribution.md), [px2 native tailcall comparison](../../archive/lessons/px2-native-tailcall-comparison.md).

On October17 the [cold-inclusive horizon study](../../archive/experiments/eval/agent-evolution/task-agent-cold-horizon/preparation.md) exposed a launcher timeout fall-through:its ten1-second startup waits expired with tsc-early still active,but it launched the long controller anyway. Functional checks and12 graph releases passed;the strict before/after reader rejected tsc-early→tsc,so all timing from that attempt is excluded. The generic component launcher now waits up to60 seconds and skips workload launch unless its recorded initial clock is exactly tsc;the unchanged final readback still rejects later changes. This changes startup readiness only,not a verifier budget or clock implementation. Raw:`results/wk-task-agent-cold-horizon-20261017T143328Z/attempts/long-forward-clock-mismatch/`;the linked excluded-attempt CSV preserves real execution and the timing refusal.

The October19 [equal-volume task-policy comparison](../../experiments/rt-live/groups-uniform-20261019-01-analysis.md) retains a distinct startup failure: native Linux could not calibrate TSC against PIT or HPET/PMTIMER, marked it unstable and stayed on HPET despite the requested reliable TSC. The existing60-second readiness loop skipped that workload; the compiled arm completed, but the entire pair receives no differential or timing credit. Six subsequent serial guest arms retain TSC before/after. Requested boot flags do not establish clock readiness. The existing strict check is unchanged; no verifier or timing budget changes. Raw:`results/rt-groups-uniform-20261019-01/observed/`.

The October29 A3b bisection reused this timing policy for output comparisons.
HPET selections exported `clock-not-ready` without launching BusyBox, and
the first classifier incorrectly called them hangs. A completed archive
did not mean the workload ran. Output-only bisection now requests
`require_tsc=False`; ordinary timing callers retain the strict default and
all runs still record their clocks. The paired KVM retry with both HPET
bodies runs the four stable workloads and matches native Linux. Its timing
fields support no cost claim. Original skipped archives and the corrected
CSV classifications remain in `results/aotbisect-a3b/class-controls/`;
the executed retry is in `results/aotbisect-a3b/output-clock-control/`.
