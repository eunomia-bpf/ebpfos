# Local callback records

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Inline private helpers receiving typed local callback records; forward stored values before scalar promotion and actual-callback specialization | Pending WK; four real source callers lose unresolved sorting-helper dependencies | Seven compiler boundary controls and both existing suites pass; KVM pending |

The C++ query reads canonical IR/BTF in place and materializes eight affected
bodies. Twenty-five helper calls inline. `static_call_init`, `groups_sort`,
`sort_extable` and `sort_main_extable` now call their supplied callbacks directly,
with matching BTF prototypes, instead of reaching `__sort_r`/`do_swap`.
`sort`, `sort_r` and the original helpers retain open inputs. LLVM verification
passes. An intermediate cleanup retained eight indirect calls in `sort_extable`;
LLVM store forwarding before scalar promotion removes them. No source-specific
function cases, callback pool, pointer permission or loop cap is introduced.

WK `162136` reports 2,910 own-body / 2,699 closure-complete, with no losses;
its sorting helpers block 9,146/9,144 compiled closures. These are priorities,
not predicted admissions. APIC/clock remain open. [Ranking](PRIORITY.md).
[CSV](local-callback-records-20261010.csv). Raw:
`results/sc-local-callback-forwarding-20261010.tar.gz` (scoped queries, actual
tools and compiler controls). No whole-image round or KVM test was launched.
