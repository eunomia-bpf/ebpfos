# The workload wrote through a read-only default mount

A workload adapter must use the source system’s write interface and mount mode. Treating a virtual command namespace like an ordinary writable shell filesystem can reject a write before the intended workload begins.

## What happened

The June 30 [filesystem reproduction report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) records a manual echo redirection to /data/a.txt failing on Mirage’s default read-only RAM mount. The successful source-derived smoke followed the examples, selecting MountMode.WRITE and tee through Mirage’s command layer, then exercised RAM/Disk cross-mount copy, find, grep, wc and cat. Raw: results/reproduction/2026-06-30-fs-workload-repro/mirage-ram-disk-cross-mount-smoke.log. The later [July 2 reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-mirage-workload-reproduction.md) passed 468 focused tests and its declared integration/example suites; these are host workload results, not new project KVM execution.

## Root cause

The adapter assumed write permission and shell redirection semantics absent from the selected source interface; the report identifies the default read-only mount.

## Options and trade-offs

Using the documented write mount and command preserves the declared workload at small adapter effort. Keeping a read-only mount is useful for a permission-negative case but cannot supply a positive write oracle. Making every mount writable changes protection semantics. The current compiler must retain Linux permission checks and source operations; stock admission checks code safety separately. This repair established functional setup, not speed.

## Decision and rule location

The smoke used the documented writable interface; the broader source remains a workload seed. [Design P4/Measurement](../design.md) owns faithful oracle inputs, and [AGENTS.md Execution evidence](../../AGENTS.md) owns executed scope.

## Notice it early

Check the mount’s actual mode and the command layer that performs the write. Distinguish a permission-negative case from failure of the intended positive workload.
