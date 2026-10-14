# Native source effects

| Generic rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Preserve complete source-body read-only effects through native import | 376 saved callee names / 1,043 call sites; three providers affect 31 calls in 23 bodies | 0; WK pending | Not run; 45 new compiler controls pass |

All 31 real calls gain the read-only source fact while retaining opaque reads
and LLVM ordering. Paired LLVM instructions match; three repeated imports
retain the facts. The providers are `native_write_cr4`, `__rdgsbase_inactive`
and `__wrgsbase_inactive`, already registered in WK's `181433Z` image.
No new native interface is needed. Segment-register effects follow
[Intel's instruction definitions](https://cdrdv2-public.intel.com/843827/253665-sdm-vol-1-dec-24.pdf).
Their decoding belongs only to the complete-body proof; general assembly
effects remain conservative.

M2's existing tool gives overlapping source reach: **1,579 CORE / 14,860 image /
840 BusyBox**. This predicts no admissions; the leading 75-root target group
still has other unknown writers. The scope reads canonical IR in place;
40 names exist, 19 have bodies, and three satisfy the new proof.
[Complete screen and call-site CSV](NATIVE-SOURCE-EFFECTS-20261014.csv).
LLVM 18.1.3; frozen baseline `68454b464`; native image `fd75117ab8d1`.
Compressed commands, source snapshots, failed checks and final comparisons:
`results/sc-native-source-effects-20261014/evidence.tar.gz`. No new KVM run.
