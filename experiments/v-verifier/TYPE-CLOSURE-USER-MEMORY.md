# User-memory compiler attempt, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**This is not a completed closure pilot.** `_copy_from_user` and
`check_zeroed_user` pass original LLVM dependency selection but fail compiler
lowering before stock admission or KVM execution. Zero new functions are
admitted and zero paired cases run. This follows the
[RCU read-side attempt](TYPE-CLOSURE-RCU-READ-SIDE.md); the earlier
[adjusted-view offset repair](TYPE-CLOSURE-DYNPTR-ACCESS.md) is completed.

The source group has two LLVM bodies, no source global storage dependency
and twelve assembly sites. The compiler now reports all twelve unsupported
sites, with the original function, operands, constraints and fault edges.
Seven occur in `check_zeroed_user`: runtime user-address-limit materialization,
STAC, LFENCE, two faulting `movq` loads with `callbr` fixup successors, and
two CLAC paths. Five occur in `_copy_from_user`: the same runtime address-limit
record, pointer clipping, STAC, the REP/alternative copy statement with its
exception table, and CLAC.

Native original-IR emission confirms actual `runtime_ptr_USER_PTR_MAX`,
`.altinstructions`, `.altinstr_replacement` and `__ex_table` sections, plus a
live alternative-section relocation to `rep_movs_alternative`. That callee
is not in the LLVM C-call graph. Its pinned assembly source retains byte,
word and string-copy paths with their distinct fault fixups. The committed
[P-ASM census](../p-asm-files/CENSUS.md) independently identifies its 113-byte
image body; decoding is not compilation or admission.

Native emission also introduces a `memset` libcall from the original LLVM
zero-fill intrinsic. This is distinct from the assembly callee. The existing
C++ `ebpfos-memory-loops` pass, including U's dynamic memset support in
`f3043d3f`, lowers the uncopied-tail zeroing to a visible byte loop.
Native code generation after that generic intrinsic lowering has only
`rep_movs_alternative` unresolved. All twelve assembly texts and constraint
pairs remain identical. This clears the intrinsic libcall issue; it does
not clear the user-access or machine-callee obligations. No product memory
loop code is changed by this step.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-user-memory-loops-closure-20261007`, [results/v-user-memory-closure-20261007.tar.gz (record)](../../archive/history/data/v-user-memory-closure-20261007.tar.gz.md), [results/v-user-memory-loops-closure-20261007.tar.gz (record)](../../archive/history/data/v-user-memory-loops-closure-20261007.tar.gz.md), `results/v-user-memory-clamp-closure-20261007/`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-user-memory).
