# Callback-field initialization did not initialize wait-entry links

A helper that initializes a callback may leave the containing list node uninitialized. Zero-filled storage is not an initialized Linux list head.

## What happened

On 2026-10-10 [b28d53b1](https://github.com/eunomia-bpf/ebpfos/commit/b28d53b1) retained the failed first KVM setup: `init_waitqueue_func_entry` followed by `prepare_to_wait` on a zero-initialized global entry left NULL links; later `list_del_init` faulted and the run ended `PX1_EXIT=137`, with no switch result. Explicit `INIT_LIST_HEAD` before preparation corrected construction; all 17 corrected cases passed. See [the report](../../experiments/proto/archive/runtime/wait-entry-rebind/analysis.md), failed `results/px1-wait-rebind-20261010a/console.log.gz` and passing `results/px1-wait-rebind-20261010b/console.log.gz`.

## Root cause

The configured helper initialized flags, private data and callback only. `prepare_to_wait` tests an already initialized node’s membership; it does not overwrite arbitrary links. The names of the helpers obscured that construction precondition.

## Options and trade-offs

Using `init_wait_func`, which initializes the list too, or explicitly initializing the list both preserve Linux’s node lifecycle at trivial effort and no meaningful ongoing performance cost. Treating zeroed links as an empty node is wrong. Repairing the harness leaves compiler and stock verifier semantics unchanged; it enables useful P5 diagnostics without proving switching. No kernel workaround is needed.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns faithful failed-run reporting. Construction is corrected in the [probe](../../experiments/proto/archive/runtime/wait-entry-rebind/probe.c); this is a diagnostic setup fact, not a new product policy.

## Notice it early

Inspect which fields an initialization helper writes. Check self-linked empty-node invariants before the first membership test and retain a setup crash separately from the experiment result.

## Related lessons

[detached wait membership](detached-wait-membership.md), [px1 wait rebind wakeup gap](px1-wait-rebind-wakeup-gap.md), [probe defined return register](probe-defined-return-register.md).

## Operations-table fixtures, 2026-10-26

The [RT table-preparation analysis and CSV](../archive/experiments/rt-linking/operations-20261026/analysis.md)
retain two further partial-initialization failures. A misc device's open path
starts `file->private_data` at the misc-device descriptor, not NULL; treating it
as the test owner faulted in `iput` during release. The fixture now initializes
its owner pointer in its own open method. Next, `new_inode_pseudo` on a tmpfs
superblock initialized the generic inode but omitted tmpfs's extended-attribute
state; destruction faulted in `simple_xattrs_free`. The fixture now uses
`shmem_file_setup` and retains that file until synchronous final release.
Both are fixture construction failures, not compiler or verifier refusals.
Raw `results/rt-operations-20261026-01/` and `-03/` retain the faults;
the corrected table runs are `-04/` and `-06/`. No call-path check repairs either
failure. The original lesson's initialization precondition applies to both.
