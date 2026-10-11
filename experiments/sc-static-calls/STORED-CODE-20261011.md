# Stored callback values retain code effects

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Follow actual function values through SSA selections, freezes, casts and integer encoding before classifying stored bytes | Pending WK; correctness repair, no admission gain claimed | Old analysis reproduces the erased-storage failure; six new store forms and both existing compiler suites pass; no KVM |

The C++ analysis now protects erased callback storage even when a known source
function shares a selection with an unknown value. Cycles retain their actual
seeds; exhausting the source-analysis work limit protects storage. This adds
no targets, prototypes, pointer authority or changes to executable IR.
Data-only cycles and selections remain data in the controls.

The existing native-record test passes 45 control groups. A lazy C++ query
materializes seven actual CORE/binding writers from canonical IR in place:
218 stores, zero changed classifications, all seven bodies LLVM-verified.
This scoped check closes no APIC or clock set. Their unresolved effects remain.

Latest full WK `052645`: 2,948 own-body admitted / 2,729 closure-complete,
zero losses; combined compiler/loader/guest delta, no credit to this repair.
Its 1,309 `llvm.compiler.used` driver failures already have U's generic
appending-linkage/section repair in `c3ff4c22a`; next WK acceptance is pending.

[Key CSV](stored-code-20261011.csv). Raw `results/sc-stored-code-20261011/`,
compressed after publication to `results/sc-stored-code-20261011.tar.gz`,
contains frozen sources/hashes, paired compiler checks, the scoped query and
suite logs. The first indirect-suite attempt stopped on a missing existing
`.ll` control in the snapshot; the complete snapshot retry passes. No canonical
IR/BTF/image copy, new closure fixture, full-image batch or guest execution.
