# Native parameter identity without whole-graph replacement, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ BTF pass adds one stock-verifier admission on the matching-image
1,031-function BusyBox cohort: **784 compiled / 7 accepted**, versus the
recorded 784 / 6 control. The new admission is `is_mergeable_anon_vma`; there
are no losses or compiler-stage regressions. Composed execution is unmeasured.

The largest resolved rejection cluster is 42 whole-record memory-span
failures. A C struct pointer arrives from the stock tracing context, but an
untagged global parameter is checked as generic memory before the source body
is reached. For `is_mergeable_anon_vma`, this attempts a 136-byte span starting
at `vma_merge_struct.mm` and fails with `cannot access ptr member mm`.

The retained call-type rule required a complete source/native graph. Kernel
source debug descriptions can contain nested forward declarations, omit BTF
pointer tags, or represent a zero-sized flexible array with an unknown count.
Completing the entire graph was tried previously without an admission gain;
that importer also encounters unsupported annotations deep in kernel graphs.

The new rule keeps the existing source prototype. Its unique native FUNC,
parameter index and actual LLVM ABI identify the parameter. It checks every
available source field, offset, qualifier and explicit tag, while allowing
those three missing-description forms. The named outer source record must be
complete, and its native name must be unique, including CO-RE flavors.
Anonymous/void pointees, wrong fields and conflicting annotations are skipped.
Existing argument contracts are preserved. Standalone value facts retain the
strict complete-graph comparison.

LLVM emits the ordinary `arg:untrusted` parameter DECL_TAG. The stock checker
resolves the actual native record and verifies reads and callers. The rule
adds no pointer trust, ownership, allocation bounds or write permission. It
imports no replacement graph and changes no checker, kernel code or limits.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-unified-typed-load-20261005/`, [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-parameter-graphs).
