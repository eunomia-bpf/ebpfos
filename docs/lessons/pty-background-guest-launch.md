# A PTY put the VM launcher into a stopped process group

A VM launch can stop before boot because of terminal job control, yielding empty logs that say nothing about kernel behavior.

## What happened

On 2026-08-08 [8ea984f3](https://github.com/eunomia-bpf/ebpfos/commit/8ea984f3) records a PTY launch whose timeout child had a different process group from the foreground terminal. vng, virtme-run and QEMU stopped; no guest observation existed. Raw: `results/experiments/kubernetes-configmap-quantitative-preflight/20260808T124612Z-w4-quantitative-preflight01`. [0908b3f6](https://github.com/eunomia-bpf/ebpfos/commit/0908b3f6) separately limits an earlier unsaved process-state observation to timeout evidence.

## Root cause

The launcher’s stdin chardev inherited the controlling terminal in a background process group.

## Options and trade-offs

Using the ordinary non-PTY Make invocation avoids that terminal relationship at trivial cost. Increasing the timeout would not make a stopped process execute. Preserve timeout evidence rather than treating it as a kernel failure. Linux and stock verification are unchanged; P4 execution claims still require an actual guest.

## Decision and rule location

The historical rerun uses the non-PTY launch path. [AGENTS.md](../../AGENTS.md) owns real KVM evidence and observed failure scope.

## Notice it early

Inspect process state, process group and terminal foreground group when logs remain empty; distinguish stopped launchers from a running guest hang.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [process group zombie completion](process-group-zombie-completion.md).
