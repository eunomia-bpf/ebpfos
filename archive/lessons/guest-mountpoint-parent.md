# The guest root did not provide a writable mountpoint parent

A mountpoint path must be creatable in the actual guest root; a conventional host directory name is not enough.

## What happened

On 2026-08-01 [d8c1654a](https://github.com/eunomia-bpf/ebpfos/commit/d8c1654a) records portal KVM run `20260801T111359Z-b3eb222` booting and formatting ext4, then failing `install -d /mnt/namei-ext-rq2`. No observation stream or controller execution existed. [The review](https://github.com/eunomia-bpf/ebpfos/blob/d8c1654a/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md) records successful cleanup.

The same infrastructure problem occurred earlier on August 1 UTC in the target-lifetime fixture: the [preflight05/06 report](https://github.com/eunomia-bpf/ebpfos/blob/f18926ed/docs/tmp/2026-07-31-rq3-target-lifetime-preflight05-06-launch-and-scratch-failures.md) records `install` failing on `/mnt/namei-ext-target-lifetime` before ext4-image creation or the lifetime runner. Raw: `results/experiments/namei-ext-target-lifetime-preflight/20260801T061240Z-target-lifetime-preflight06/`. The preceding attempt was a distinct PTY launcher failure; neither supplies a memory-lifetime result. The [one-line forward repair](https://github.com/eunomia-bpf/ebpfos/commit/f18926ed) moved scratch to `/tmp`, where the shared launcher supplied a writable overlay, while retaining a fresh scratch tmpfs and a loop-backed ext4 working set. The [next preflight](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight07-bounded-history-repair.md) mounted both and entered the runner, then failed on incomplete evidence capture. Thus the later failure confirms setup progressed; it does not turn the repaired mountpoint into a successful lifetime experiment.

## Root cause

The virtme guest root lacked a creatable /mnt parent.

## Options and trade-offs

Moving the mountpoint under writable guest /tmp costs little; mounting the same ext4 image before fixture creation preserves the measured filesystem. Changing the backing filesystem merely to make setup pass would change the workload. Adding a new writable overlay at `/mnt` is an available launcher change with more configuration/cleanup effort; choosing the existing `/tmp` overlay fixes setup without changing the intended lower filesystem. This comparison follows from the cited fixture report and repair, with no isolated timing. No stock-verifier change is involved; P4/P6 depend on the mounted backing, not the directory name.

## Decision and rule location

The historical mountpoint was relocated while keeping ext4 checks. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution scope.

## Notice it early

Check parent writability in the actual guest, then verify the filesystem after mounting and before creating timed fixtures.

## Related lessons

[benchmark storage backing](benchmark-storage-backing.md), [workload oracle boundaries](workload-oracle-boundaries.md).

## Minimal-root application recurrence (October17)

The [WK application baseline](../../experiments/eval/task-applications/analysis.md) starts its native controller but stops before all jobs: both job tables contain only headers and controller status is7. The common initramfs transport creates bin/dev/proc/sys/output/trace, but no `/tmp`; the controller attempted a child directory under that absent parent. Create the parent before timing and record its actual filesystem magic, preserving the failed boot and source/binary. Moving a host recipe to a minimal guest does not provide conventional scratch directories automatically. [Initial refusal CSV](../../experiments/eval/task-applications/initial-refusal.csv); raw `results/wk-task-applications-20261017T211819Z/kvm-missing-tmp/`. This is setup failure, with zero application or compiled-execution credit.
