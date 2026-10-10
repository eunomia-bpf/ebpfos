# Startup invoked cat before BusyBox installed its applet links

A minimal initramfs can contain BusyBox without its command symlinks. Invoking an applet by its ordinary name before installation can silently empty a command variable and run the wrong workload.

## What happened

On 2026-10-03, 83e5f698 retained the canonical-nine-handler failure: startup cat preceded applet-link installation, emptied the command, and failed the native-output oracle. The corrected harness used /bin/busybox cat during startup; the final run supplied the timing/workload evidence. The failed console was excluded from timings. Raw: results/s-composed-perf-20261003/{canonical-nine-handler,canonical-nine-handler-final}/. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Root cause

On 2026-10-10 [6f97305a](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a)'s focused unused-pointer control encountered the same availability assumption in output transport: guest `tar` invoked a missing `gzip` applet name. Explicit `busybox gzip` repaired transport. The [analysis/CSV](../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md) retain `results/v-unused-prototype-20261010.tar.gz` member `focused-transport-failed-kvm.log`; the failed transport attempt remains excluded. This establishes an orchestration recurrence, not another compiler rejection or additional admission.

The full S report identifies startup ordering and the absent ordinary applet name. Inference: a tool available later in init was assumed available while constructing the workload. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Options and trade-offs

Calling the actual BusyBox binary with its applet is small orchestration work and preserves the intended command. Installing links first also works when startup permits it. Accepting an empty command changes the oracle and can inflate success. This affects diagnostic workload fidelity rather than stock verifier semantics or product call performance; timing needs the corrected executed command. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Decision and rule location

Startup used the explicit BusyBox applet and retained stdout/exit checks. [Design Measurement](../design.md), [empty workload oracle](empty-workload-oracle.md) and [AGENTS.md Execution evidence](../../AGENTS.md) require the actual workload. The setup bug was fixed. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Notice it early

Run startup commands before and after applet installation in a small guest fixture. Fail a missing command reader or empty required command, and compare the complete intended output. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Related lessons

[Unused pointer control](unused-pointer-prototype-checks.md), [compressed derived inputs](derived-unit-compression-format.md), [guest output attribution](guest-output-attribution.md), [empty workload oracle](empty-workload-oracle.md).
