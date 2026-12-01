# A fresh ext4 filesystem was not an empty directory

A clean filesystem can contain structural entries created by the filesystem tool itself.

## What happened

On 2026-08-08 [d85a1b9e](https://github.com/eunomia-bpf/ebpfos/commit/d85a1b9e) records 3,816 passing KVM observation rows but failed completion because the ext4 root contained `lost+found`. Raw: `results/experiments/kubernetes-configmap-quantitative-preflight/20260808T133403Z-w4-quantitative-preflight03`.

## Root cause

The finalizer equated workload cleanup with an empty root, ignoring mkfs.ext4’s recovery directory.

## Options and trade-offs

Requiring only an empty `lost+found` and rejecting every other root entry preserved actual leak detection at trivial effort. Ignoring arbitrary leftovers would weaken it; deleting filesystem structure is unnecessary. Linux and stock verification stay unchanged. Passing raw rows remain diagnostic, rather than becoming a retroactively completed P6 measurement.

## Decision and rule location

The historical finalizer was corrected; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failed-run reporting.

## Notice it early

Inspect a newly formatted filesystem before defining its post-cleanup state; test both expected structure and extra-file failures.

## Related lessons

[benchmark storage backing](benchmark-storage-backing.md), [unnecessary admission gates](unnecessary-admission-gates.md).
