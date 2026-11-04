# Native pointer identity in original global bodies, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The complete matching-image 1,031-function stock KVM cut admits **9/784**,
versus the recorded **7/784**. `__x64_sys_rseq` and `sigaction_compat_abi` are
newly admitted, with no losses or compiler-stage regressions. Composed
execution is unmeasured.

A generated export can already carry a native struct pointer, while its call
to the original global body loses that kind. For example, `avg_vruntime`
receives an `untrusted_ptr_cfs_rq` but the original global parameter is checked
as a generic memory span: `access beyond struct load_weight at off 0 size 256`.
The same loss affects the configured syscall bodies that now verify.

The C++ LLVM BTF pass now applies the existing stock `arg:untrusted` contract
to matching original global definitions in a module with a published stock
fentry admission root. Their actual LLVM symbol and source debug name must
match a unique native BTF FUNC, with matching actual LLVM ABI and parameter
index. Native record names must be unique, including CO-RE flavors. Compiler
adapters with inherited debug names and source-only modules are skipped.

The existing source/native graph checks still apply: available fields,
offsets, qualifiers and explicit tags must agree. The unique native parameter
can anchor the previously retained nested-FWD, omitted-pointer-tag and
flexible-array recovery. The source prototype is preserved. Existing argument
contracts are retained; anonymous, void and incompatible types are skipped.
No instruction, function linkage, kernel code, checker or limit changes.
The contract supplies native pointer kind, with no trust or write permission;
the stock verifier checks callers and field accesses.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-source-globals-20261005.tar.xz](../../results/v-btf-source-globals-20261005.tar.xz), [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-source-globals).
