# Actual callable linkage in BTF, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`8de8e4de` repairs emitted BTF linkage in the product C++ LLVM finalizer.
The 6531 matching-image measurement remains **790 built / 22 accepted /
21 clean composed functions**. **No new function passes load or runs composed.**
The repair clears the first container-class failure in 73 targeted roots;
each reaches another stock rejection. First-failure classes (a)/(b)/(c) change
from **201/41/526** to **135/43/590**. These are diagnostic changes, not gains
in the execution metric.

LLVM internalization already makes source helpers internal, but their source
`DISubprogram` can still describe a global callable. LLVM then emits
`BTF_FUNC_GLOBAL`, and stock global-call checking converts an untagged struct
argument into a whole-record memory contract. For example,
`__x64_sys_arch_prctl` fails a 168-byte `pt_regs` argument check against its
first eight-byte member, before the function's body is checked.

The finalizer now makes the debug linkage agree with the existing LLVM
linkage. It preserves executable instructions, actual linkage, signatures,
source type nodes, compile units, annotations, SSA debug operands, inline
scopes, labels and cyclic loop locations. It handles both debug intrinsics
and LLVM 18 debug records, including assignment records and their locations.
Exports remain global; already internal source helpers emit static BTF and
retain the caller's actual pointer facts. The standalone ABI debug pass uses
the same implementation. No checker, limit, kernel code, pointer trust or
field permission changes.

This uses the latest completed **1,006-root 6531 cohort**, compiler baseline
`db39f5fc`, and durable runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
It differs from the coordinator's earlier 110 container / 67 scalar snapshot:
the completed baseline has **120 container / 76 scalar first failures**.
Stock Linux 7.1.8 and LLVM 18.1.3; image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-container-6531-20261006.tar.gz](../../results/v-container-6531-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-callable-linkage).
