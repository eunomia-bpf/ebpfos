# Startup invoked cat before BusyBox installed its applet links

A minimal initramfs can contain BusyBox without its command symlinks. Invoking an applet by its ordinary name before installation can silently empty a command variable and run the wrong workload.

## What happened

An earlier compiler-workload occurrence on 2026-09-19 distinguished direct BusyBox dispatch from shell pathname lookup. The [September 19 fixture/path correction](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813) found the fixture validator scanning every argument for applet names, even when BusyBox dispatched the applet without a separate executable path. Its complete four-file patch restricted that lexical path check to arguments after `-c`, retained `/bin/busybox`, and exposed `/bin/echo` as a hardlink instead of modeling the configured shell builtin set. The commit body reports that removing `/bin/cat` from the required-path set was rejected. It supplies no named raw guest run for the repair; the [whole corrected archive/host test](https://github.com/eunomia-bpf/ebpfos/blob/f81a91497bc84d11a0e6ca48c6bc8f6aac1e2db1/tests/target-immutable-ramfs/test_target_immutable_ramfs.py) uses host chroot. These are fixture/path controls, not compiled BusyBox or stock-admission results.

On 2026-10-03, 83e5f698 retained the canonical-nine-handler failure: startup cat preceded applet-link installation, emptied the command, and failed the native-output oracle. The corrected harness used /bin/busybox cat during startup; the final run supplied the timing/workload evidence. The failed console was excluded from timings. Raw: results/s-composed-perf-20261003/{canonical-nine-handler,canonical-nine-handler-final}/. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Root cause

Inference from the [September 19 fixture/path correction](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813): executable availability was described without specifying how the command was invoked. The earlier validator over-required applet paths for direct dispatch; the later startup and transport failures assumed ordinary applet names already existed. A BusyBox binary alone and a PATH-resolved applet are different dependencies. The September lexical repair is not a general shell parser or proof for every BusyBox configuration.

On 2026-10-10 [6f97305a](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a)'s focused unused-pointer control encountered the same availability assumption in output transport: guest `tar` invoked a missing `gzip` applet name. Explicit `busybox gzip` repaired transport. The [analysis/CSV](../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md) retain `results/v-unused-prototype-20261010.tar.gz` member `focused-transport-failed-kvm.log`; the failed transport attempt remains excluded. This establishes an orchestration recurrence, not another compiler rejection or additional admission.

The full S report identifies startup ordering and the absent ordinary applet name. Inference: a tool available later in init was assumed available while constructing the workload. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Options and trade-offs

For the September workloads, direct `busybox <applet>` avoids an extra pathname while preserving that declared invocation. Hardlinking shell-invoked applets keeps ordinary PATH behavior without duplicating the executable; maintaining an exact builtin set costs configuration-specific analysis. A conservative fixture path check is simpler but can over-require unused names. Zero alias payload still has archive metadata cost, as [the size lesson](hardlink-payload-versus-archive-size.md) records. These choices preserve the named Linux workload and leave stock verifier checks and actual compiled execution separate; no speed result follows. [September 19 fixture/path correction](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813).

Calling the actual BusyBox binary with its applet is small orchestration work and preserves the intended command. Installing links first also works when startup permits it. Accepting an empty command changes the oracle and can inflate success. This affects diagnostic workload fidelity rather than stock verifier semantics or product call performance; timing needs the corrected executed command. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Decision and rule location

The September fixture narrowed the check to its shell-script arguments and supplied its declared applet links. That host repair and the later explicit BusyBox startup calls address their recorded scopes. Current [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) require the intended workload on the actual compiled kernel; the old fixture parser is not a product admission rule. Full compiled boot/workload remains **open** in [implementation.md](../implementation.md). [September 19 fixture/path correction](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813).

Startup used the explicit BusyBox applet and retained stdout/exit checks. [Design Measurement](../design.md), [empty workload oracle](empty-workload-oracle.md) and [AGENTS.md Execution evidence](../../AGENTS.md) require the actual workload. The setup bug was fixed. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Notice it early

Compare direct dispatch, a PATH-resolved command and a shell builtin under the configured BusyBox build. Check the archive path needed at the point of invocation, rather than treating any matching argument word as a command. These are proposed controls for the recorded over-requirement and availability failures; this audit ran none. [September 19 fixture/path correction](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813).

Run startup commands before and after applet installation in a small guest fixture. Fail a missing command reader or empty required command, and compare the complete intended output. [Whole era S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md), [dated commit](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698).

## Related lessons

[Unused pointer control](unused-pointer-prototype-checks.md), [compressed derived inputs](derived-unit-compression-format.md), [guest output attribution](interleaved-serial-records.md), [empty workload oracle](empty-workload-oracle.md).

The October 12 [register-output control/CSV](../../experiments/v-verifier/REGISTER-OUTPUT-ABI-20261012.md) repeats the transport trap: directly invoking BusyBox tar with `-z` still makes tar search PATH for gzip. The failed `callers-attempt1/kvm.log` retains `tar: can't execute 'gzip'`; its verdicts are unmeasured because transport failed. An explicit `busybox tar | busybox gzip | busybox base64` pipeline exports the complete load-only records on retry. Raw: `results/v-register-output-20261012/raw.tar.gz`; no invalid control is executed.
