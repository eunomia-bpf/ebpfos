# Resumable implementation BTF, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ LLVM loop-step lowering now describes its private continuation
implementation with its actual argument list and local linkage. It preserves
the source type graph, parameters, locations and compile unit. The stock
checker and its limits are unchanged. No removed Python generator, source/IR
text generator, kernel-source rewrite or ELF repair is used.

In the largest remaining type-offset cluster, `mutex_trylock` and
`down_read_trylock` retain their source parameter nodes and a compatible
native record description. Their resumable implementations acquire an extra
continuation pointer in LLVM IR, but `CloneFunctionInto` retains the original
global one-argument debug signature. LLVM emits that signature into BTF even
though the implementation already has internal LLVM linkage. Stock global
call checks then reject whole-record accesses of 24 and 32 bytes against an
anonymous eight-byte embedded record.

The correction belongs to the cloning operation in
[loop_steps.cpp](../../tools/componentizer/plan/loop_steps.cpp). It creates a
local implementation subprogram, appends the actual continuation-pointer
type, and remaps the source signature, retained nodes and instruction debug
uses through one metadata graph. Recovered native types can themselves be
scoped to the source subprogram; remapping the variables without the
signature leaves different parameter type nodes. The complete remap keeps
them identical. Actual source compile units remain module roots.

The continuation parameter has a valid BTF identifier and a whole-value
debug description. Retained source parameters are installed after DIBuilder
finalization, which otherwise overwrites them. The initial diagnostic with
unnamed arguments produced invalid BTF that libbpf discarded; its rejection
shift is not evidence of successful type propagation. That trial is retained
separately. The final real-cut retry loads BTF without error, passes both
typed native pointers into the private implementation, and stops at atomic
compare-exchange. Both remain unaccepted.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-intrinsic-params-20261005.tar.gz](../../results/v-btf-intrinsic-params-20261005.tar.gz), [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz), [results/v-btf-intrinsic-params-20261005-archive-check.json](../../results/v-btf-intrinsic-params-20261005-archive-check.json).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-step-scopes).
