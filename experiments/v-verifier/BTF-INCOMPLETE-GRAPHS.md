# Incomplete native parameter graphs, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Three C++ recovery candidates each compile **150** captured cut functions and
admit **seven** in KVM. The broadest candidate reduces first class (a) failures
from **77 to 46**, but adds no admissions. The candidates are reverted because
they do not increase admission coverage. The retained compiler remains
`46662a6d`: **150 compiled / 7 accepted**, classes **77/10/56 (a)/(b)/(c)**.
No composed execution was measured.

The LLVM API diagnostic finds source forward declarations where the native
function's BTF describes complete records, missing pointer type tags, and
unsized arrays represented differently. LLVM describes C flexible arrays
with zero storage and a constant subrange count of -1; BTF uses zero elements.
The existing complete-graph comparison rejects that representation difference.

All candidates use libbpf's C BTF API and normal LLVM debug descriptions:

1. Permit consistent nested forward declarations when matching a resolved
   native function parameter. Standalone source-value matching stays strict.
   The generated parameter's outer record must remain complete and named.
2. Complete the generated entry's parameter graph from the native prototype,
   including absent pointer tags. Existing fields, qualifiers and explicit
   tags must agree; incompatible or unsupported graphs are skipped. Original
   source function scopes and casts remain intact. LLVM emits the completed
   BTF and standard `arg:untrusted` parameter contract.
3. Normalize zero-storage, count -1 arrays to BTF zero elements in graph
   comparisons. Dynamic bounds and other negative counts remain unsupported.
   No flexible-array element allocation bounds are inferred.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-incomplete-20261005.tar.gz](../../results/v-btf-incomplete-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-incomplete-graphs).
