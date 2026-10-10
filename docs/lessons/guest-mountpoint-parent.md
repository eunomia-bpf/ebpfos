# The guest root did not provide a writable mountpoint parent

A mountpoint path must be creatable in the actual guest root; a conventional host directory name is not enough.

## What happened

On 2026-08-01 [d8c1654a](https://github.com/eunomia-bpf/ebpfos/commit/d8c1654a) records portal KVM run `20260801T111359Z-b3eb222` booting and formatting ext4, then failing `install -d /mnt/namei-ext-rq2`. No observation stream or controller execution existed. [The review](https://github.com/eunomia-bpf/ebpfos/blob/d8c1654a/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md) records successful cleanup.

## Root cause

The virtme guest root lacked a creatable /mnt parent.

## Options and trade-offs

Moving the mountpoint under writable guest /tmp costs little; mounting the same ext4 image before fixture creation preserves the measured filesystem. Changing the backing filesystem merely to make setup pass would change the workload. No stock-verifier change is involved; P4/P6 depend on the mounted backing, not the directory name.

## Decision and rule location

The historical mountpoint was relocated while keeping ext4 checks. [AGENTS.md](../../AGENTS.md) owns execution scope.

## Notice it early

Check parent writability in the actual guest, then verify the filesystem after mounting and before creating timed fixtures.

## Related lessons

[benchmark storage backing](benchmark-storage-backing.md), [workload oracle boundaries](workload-oracle-boundaries.md).
