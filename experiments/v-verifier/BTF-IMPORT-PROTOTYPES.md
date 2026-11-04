# Native import prototype recovery and direct LLVM retry (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ BTF pass now restores native import declaration prototypes when they
are absent or contain erased pointer pointees or missing pointer type tags.
It matches the actual ELF symbol and checks the entire actual LLVM ABI against
the unique matching-image BTF function. Precise imports and all existing
definition prototypes remain intact. Unsupported declaration tags still
prevent import; no scalar is asserted to be a trusted pointer, no source
instruction changes, and no verifier or loader/checker changes are made.

The new regression simulates the compiler's generic scalar/`void *` fallback
with LLVM APIs. Three erased declarations recover their recursive native
pointees, const qualifier and pointer tag in actual LLVM-emitted BTF. With
one ABI mismatch, only the other two recover. Fully stripped prototypes also
recover, and an ordinary declaration with an omitted pointer tag recovers
that tag. A repeated pass changes no prototype/BTF; executable bytes remain
identical. The definition/frame regression also passes.

The earlier pointer-tag fixture attached the attribute after `*`, where Clang
silently ignored it. The fixture now attaches it to the pointee type and
asserts a real `BTF_KIND_TYPE_TAG` exists before testing recovery. This closes
a missing assertion in the earlier report's tag coverage. The correct placement
is described in [Clang's attribute reference](https://clang.llvm.org/docs/AttributeReference.html#btf-type-tag).
An initial annotation iterator hit LLVM's typed-array assertion; raw metadata
operand traversal fixes that failure and the tagged repeated-pass regression
now exercises it. Failed diagnostics are retained with the raw run.

Inputs are the same 100 captured typed-entry IR modules for all 101 class (a)
roots of the pinned 1,031-function BusyBox cohort. The absent input remains
`proc_self_get_link`, whose preceding pipeline failed on a memory intrinsic.
This is a diagnostic retry on frozen IR, not a fresh unified product build.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-imports-20261005.tar.gz](../../results/v-btf-imports-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-import-prototypes).
