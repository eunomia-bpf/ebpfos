# Caller-context GEP layouts after machine lowering, 2026-10-03

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

This closes S's pending compiler work before returning to composed execution
performance. The generic entry-root rule resolves GEP offsets from actual
constant caller integers, including callee arguments and constant expressions.
Ordinary LLVM integer simplification also recognizes `unknown & 0`. Unknown
map contents are not assumed constant; source GEPs, memory operations and
branches remain intact. Overflow, map extent, map key and stack allowances
remain unchanged, as do stock verifier semantics and budgets.

With `--root-after-lowering`, the runner first preserves basic checked map
bindings before x86 lowering, then constructs pointer graphs afterward.
Recognized machine memory operations have become LLVM loads, stores and
atomics at that point. A second entry-root pass reuses the checked parent
lookup instead of creating it again. This preserves roots whose memory
operand P later represents with opaque assembly. If codegen fails, the
runner retries the established early-root ordering and preserves the first
attempt's logs in `lowered-root-attempt/`. The ordering option is off by
default so callers pinning older root plugins keep their existing pipeline.

The real four-vCPU KVM pilot is **6 compiled / 4 admitted → 6 compiled /
6 admitted**. It adds `__put_unused_fd` and `file_close_fd_locked`; controls
`pid_child_should_wake`, `_raw_read_unlock`, `rcu_segcblist_accelerate` and
`inode_init_owner` retain admission. Both new entries use the existing
synthetic fd 0 caller contract and retain unknown fdtable contents. This is
not admission for every native fd or execution of native file ownership.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-root-layout-20261003/merged/`, `results/s-busybox-constant-gep-20261003/selected/`, `results/s-busybox-constant-gep-20261003/enrich-full/`, `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#lowered-context-geps).
