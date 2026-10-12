# Numeric graphs after constant binding

Raw: `results/v-bound-graph-20261012/`; [key CSV](BOUND-NUMERIC-GRAPHS-20261012.csv).

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Fold constant-bound source guards before numeric-use proofs; recheck available call graphs after specialization | Pending WK; repairs repeat-preparation profile loss in four existing control callers | 2,048 separate-native KVM observations, zero differences; 2,033 distinct results |

The existing ABI suite now passes, including dead-call removal, exclusions and repeat preparation. Five positive/six excluded numeric graphs pass; an address-reconstructing body still invalidates its own profile, its caller's profile and the reader graph. Four actual source bodies covering the existing `alternative_instructions`/`proc_doulongvec_minmax_conv` bindings prepare successfully; no original load or full-image run. The literal-record compatibility controls pass. No verifier, pointer permission, budget or KOperation changes.

The KVM control admits at 314 processed instructions, with the one-million limit unchanged. The first attempt admitted but did not execute because the source entry name differed from the emitted BTF name; the corrected run names the actual verified entry. Both attempts and the initial host call-without-debug-location diagnostic are retained. WK's completed `163930Z` wave predates this repair; its 3,184 admissions cannot establish this rule's gain.
