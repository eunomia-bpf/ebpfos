# Retrying a full futex timeout extended the original wait

Replaying a timed wait with its original relative duration starts a new deadline. A restart that intends to preserve the outstanding wait must retain elapsed time and the original deadline, as well as its address and source effects.

## What happened

On 2026-10-10 [bf6c82f2](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2) interrupted native shared-futex waits about 80 ms into an original 200 ms timeout. Eight explicit old-address/full-duration retries finished at 280.40–280.71 ms, 80.20–80.49 ms later than their independent reference duration. Eight replacement-address retries using the original monotonic deadline finished at 200.13–200.40 ms. Kernel stop/continue also retained the original duration while restoring the old address. Evidence: [signal-restart report](../../experiments/proto/archive/process-versions/futex-signal-restart/README.md), `results/px1-futex-signal-restart-20261010a/console.log.gz`. Storage remained live; no code was replaced or eBPF admitted.

## Root cause

A full relative retry constructs another 200 ms wait after the already elapsed interval. The source control distinguishes that API choice from preserving a saved absolute deadline.

## Options and trade-offs

Full-duration retry is simple but changes source-visible timeout behavior. Retaining the deadline and recomputing remaining time, or using the appropriate absolute-time API, costs state and clock-domain reasoning and preserves the tested duration. It does not by itself preserve queue identity or handled-signal behavior. The observed syscall/scheduling ranges are no latency guarantee or compiled-runtime performance result. These alternatives fit [Design P4/P5](../design.md), with stock admission still untested.

## Decision and rule location

[Design Safety](../design.md) owns faithful wait restart and abstract-state preservation. The native explicit retry is diagnostic, not a transparent product algorithm; general restart remains open.

## Notice it early

Interrupt partway through a nonzero timeout and compare total elapsed wait against an untouched reference. Track clock domain, stop intervals and the original deadline separately from a retry's local duration.

## Related lessons

[Restarted futex key](px1-futex-restart-address-deadline.md), [timer deadline state](px1-timer-deadline-state.md), [handled-signal outcome](futex-handled-signal-restart.md).
