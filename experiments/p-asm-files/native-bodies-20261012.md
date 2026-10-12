# Original inline body emission

Raw: `results/p-native-bodies-20261012/` (gzip throughout).
[Key CSV](native-bodies-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain original header functions by taking their addresses in one configured build | 0 claimed; 86 bodies/prototypes emitted across 21 source families | Host ELF/FUNC/VAR/LLVM checks pass; KVM/registration pending |

All 86 retain their C ABI, with at most four arguments. User tags survive on
both raw-copy directions and clear-user; original alternatives, exception
tables and REP recovery references remain. No body, prototype or assembly is
rewritten. The initial Boolean-width diagnostic failed, then passed after
distinguishing BTF byte storage from LLVM `i1`; both data are retained.

The retained SC image has none of these bodies/prototypes, and saved WK
`115821Z` has no standalone entries for them. Caller imports must occur before
source inlining; this object alone changes no existing canonical caller.
SC owns linking, span/return/context contracts and registration; WK measures.
The five remaining selections are three barrier macros and private TLB/SHA
source boundaries; SHA also needs its six-argument ABI and FPU scope resolved.
