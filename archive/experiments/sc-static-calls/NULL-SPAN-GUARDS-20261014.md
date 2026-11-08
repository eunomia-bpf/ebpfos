# Source non-null guards in memory effects

| Generic rule / cause group | Functions checked | Newly admitted | Differential test |
|---|---:|---:|---|
| Exclude a literal NULL input after checking the exact selected pointer | 464: all 423 BusyBox writers + 105 indirect roots, overlapping; four change | 0 | Not run; 14 compiler controls pass |

Unknown stores fall **706→698** across 3,380 checked stores. All 2,820 pointer
identities, 199 indirect-site field sets and source operands remain identical.
Other inputs and intermediate callback views stay checked; cyclic spans keep
their existing proof. The baseline fails the new guarded-data assertion, while
the candidate passes the existing object-type suite and new boundary controls.
No newly closed target set is claimed; WK barrier/closure acceptance is pending.

M2's saved WK `200028Z` graph gives the changed group source reach of
1,576 CORE / 14,857 image / 839 BusyBox roots; an independent reverse traversal
agrees. These overlapping counts are not predicted admissions. The preliminary
423-writer screen found no fixed native-access summaries, so that candidate
was withheld. [All functions, sites, counts and controls](NULL-SPAN-GUARDS-20261014.csv).

Compiler base `d00b43cec5d2`, LLVM 18.1.3; WK prepared blob `4ba598f642f2`
and canonical BTF read in place. No KVM or whole-image run. Compressed sources,
commands, paired outputs and initial diagnostic build failures:
`results/sc-null-span-guards-20261014/evidence.tar.gz`.
