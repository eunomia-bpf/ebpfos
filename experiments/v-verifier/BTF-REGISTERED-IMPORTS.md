# Registered native import types, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ LLVM/libbpf pass now recovers erased native import prototypes when
upstream's function-level `bpf_kfunc` registration marker is the only native
annotation. It preserves the source declaration's scope, locations, retained
parameter variables and annotations. Source commit `7be0c44c` is pushed.
The matching-image full replay recovers 143 additional import prototypes in
21 roots, but remains **747 compiled / 20 accepted / 17 clean composed**:
**V gain 0**. Remaining type-class failures need further work.

The earlier `23730fa0` rule exempted registration markers in the call-parameter
consumer, but native import prototype recovery still rejected every tagged
FUNC. This step uses the same signature-annotation predicate for imports.
Parameter markers, value tags, unknown annotations, incompatible LLVM ABI,
ambiguous native names and mismatching available source layouts still block
recovery. The native registration marker remains on native BTF; it is not
copied onto BPF imports. No pointer trust or write permission is granted.

When a real source declaration already has a scope, the pass constructs a
new uniqued declaration `DISubprogram` with the recovered signature and
retains its source fields. Retained parameter nodes receive the same recovered
types and scope. Definitions retain their existing distinct scope; adapter
scopes inherited from other functions are not treated as native declarations.
This repairs the lost type at its LLVM origin without changing source
operations, ABI, field offsets, visibility, checker rules or budgets.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz), [results/v-btf-global-imports-20261005.tar.gz](../../results/v-btf-global-imports-20261005.tar.gz), [results/v-btf-field-access-20261005.tar.gz](../../results/v-btf-field-access-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-registered-imports).
