# Exact native pointer identity at the entry, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

A C++ entry-lowering trial on the pinned cut admits **9/73**, equal to a
fresh control. It is reverted. Routing around the ambiguous native record
name does not add an admission on this image. The retained full result is
**784 compiled / 9 accepted**, recorded in `3c6aaa1a`, not reloaded here.
No composed execution or gain is demonstrated.

The preceding [native alias trial](BTF-NATIVE-ALIASES.md) shows that the stock
global-function checker rejects duplicate native struct names even when
their C graphs agree. Twenty retained class (a) functions encounter that
boundary. Their real tracing context identifies a native parameter by its
source FUNC and argument index, rather than resolving a record by spelling.

The compiler already emits a checked native-context entry for signatures
with more than five LLVM arguments or a native by-value argument. The trial
extends that C++ lowering to a native struct-pointer argument whose record
name has multiple native definitions, including CO-RE flavors. It reads the
matching BTF through libbpf's C API. The actual native signature and its
argument word order remain the binding contract.

For these signatures, the tracing root becomes the actual component entry.
LLVM inlines the forwarding wrapper and makes its source callees genuinely
private. The emitted object has no separately callable native-ABI wrapper.
The stock checker checks those private bodies from their real caller context;
there is no falsely static description of a public export. All 26 converted
objects have only `ebpfos_program` as BTF_FUNC_GLOBAL, with retained original
bodies BTF_FUNC_STATIC. The final C++ entry validator accepts their real
native-context contract. Native parameter BTF IDs, source types and body
structure are retained. No scalar address is asserted to be a trusted pointer.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-context-20261005.tar.xz](../../results/v-btf-context-20261005.tar.xz), [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz), [results/v-btf-linkage-20261005.tar.xz](../../results/v-btf-linkage-20261005.tar.xz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-native-context).
