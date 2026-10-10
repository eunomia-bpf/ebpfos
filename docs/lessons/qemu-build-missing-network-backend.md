# The selected QEMU binary lacked the network backend

A VM runner can find QEMU on PATH and still fail before boot because that build lacks the networking mode requested by the guest command.

## What happened

The [July 1 VM retry](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-yolofs-e2e-vm-retry.md) selected `/usr/local/bin/qemu-system-x86_64` and exited 2 with `network backend user is not compiled into this binary`. Putting `/usr/bin:/bin` first started the guest, although readiness still failed. Raw: `results/reproduction/2026-07-01-official-workloads/yolofs-e2e-vm-retry/yolofs-test-e2e-vm-retry.log` and `yolofs-test-e2e-vm-retry-system-qemu.log`. The [July 2 compat reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) retained that PATH choice and eventually passed 593 mounted tests after further environment repairs.

## Root cause

The first QEMU build omitted user networking; the retry directly reports that feature mismatch. Finding an executable did not establish the needed build capabilities.

## Options and trade-offs

Selecting the installed compatible build is cheap and preserves the upstream VM network setup. Rebuilding QEMU costs time and disk; changing to another network mode changes environment requirements and needs a new readiness check. None changes Linux filesystem semantics or establishes stock BPF admission. Failed startup contributes no workload performance result.

## Decision and rule location

The historical backend mismatch was bypassed with system QEMU. [AGENTS.md Execution evidence](../../AGENTS.md) owns actual guest evidence; [design Measurement](../design.md) owns matched execution conditions.

## Notice it early

Keep the resolved executable and first startup error. Check the requested backend before an expensive guest run, and distinguish successful QEMU startup from a completed workload.
