# Native registration marker and pointer recovery, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ BTF call-type consumer now distinguishes the upstream function-level
`bpf_kfunc` registration marker from unsupported signature annotations.
The focused matching-image stock KVM load adds `name_to_int`; its real
composition run executes twice with no fallback and identical BusyBox output.
The original pinned cut remains 784 compiled / 9 accepted, classes 24/17/734.

The largest remaining matching-c775 class (a) cluster has 47 typed-offset
rejections. The captured `name_to_int` source has a complete `const struct
qstr *` parameter whose graph exactly matches the native FUNC parameter.
Its LLVM body and published export retain the pointer description. Native
`resolve_btfids` adds a function-level `bpf_kfunc` declaration marker, and the
compiler rejects every tagged native FUNC before considering the available
argument graph. The export therefore receives no stock struct-pointer
contract. The checker treats its argument as a generic 16-byte memory span,
which fails against qstr's anonymous eight-byte embedded record.

[23730fa0](../../tools/componentizer/btf_type_pass.cpp) separates registration
markers from signature annotations when the existing call-type consumer
checks the native FUNC. Only the non-value, component -1 `bpf_kfunc` marker
is exempt. Parameter markers, value tags and other native annotations still
block that recovery. Record/member/global import handling remains unchanged.
The unique native FUNC, actual LLVM ABI, named record identity and source
field/qualifier checks still apply.

The marker stays on the native function and is not copied onto ordinary BPF
functions. Source annotations are retained. The existing `arg:untrusted`
contract carries native pointer kind, grants no pointer trust or write
permission, and remains checked at every caller and field access. Native
registration, authority, checker semantics and budgets are unchanged.
No kernel source, operations, function visibility, source/IR text generator
or emitted ELF is rewritten.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-record-access-20261005.tar.gz](../../results/v-btf-record-access-20261005.tar.gz), [results/v-btf-intrinsic-params-20261005.tar.gz](../../results/v-btf-intrinsic-params-20261005.tar.gz), [results/v-btf-record-access-20261005-archive-check.json](../../results/v-btf-record-access-20261005-archive-check.json).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-kfunc-marker).
