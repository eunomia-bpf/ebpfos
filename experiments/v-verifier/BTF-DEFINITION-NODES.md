# Recovered definition parameter nodes, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ BTF pass now keeps a completed definition prototype and its parameter
debug variables consistent. Paired full frozen d93 builds and stock KVM loads
remain **148 compiled / 17 accepted**, classes **(a)/(b)/(c) 22/9/100**, with
no admission gain or loss. V composed gain is zero.

The definition-record recovery in `9dac32e1` completes a forward-only outer
parameter from the matching native FUNC and retains the original source
scope. It replaced the DISubprogram signature but left DILocalVariable
parameter types unchanged, both in retained nodes and debug-value uses.
The call-contract consumer requires those parameter types to match the
signature, so it could skip the recovered pointer.

The new regression reproduces that disagreement with the committed pass.
The C++ repair replaces the affected parameter nodes through LLVM APIs and
updates their debug intrinsic uses. Names, argument indices, scopes, source
locations, flags, alignment and annotations are retained. Other locals stay
in their original source scopes. Native prototype selection, ABI/layout
checks, pointer authority and uniqueness guards are unchanged.

The final fixture includes a forward-only pointer, a complete qualified
pointer and a scalar. One completed prototype now carries both pointer
contracts; actual emitted BTF preserves both source annotations and
`arg:untrusted`. Repeat-pass idempotence and emitted native type graphs are
checked. The earlier captured one-pointer fixture reports zero contracts
for the control and one for the candidate. These are host compiler fixtures,
not stock-kernel admission or composed execution.

The import/definition regression, existing type recovery test and eight
source-record graph/layout cases pass. The control fails the new consistency
check with `parameter 1 debug variable disagrees with recovered prototype`.
No Python product generator or source/IR regular-expression generator is used.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-definition-nodes-20261005.tar.xz](../../results/v-btf-definition-nodes-20261005.tar.xz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-definition-nodes).
