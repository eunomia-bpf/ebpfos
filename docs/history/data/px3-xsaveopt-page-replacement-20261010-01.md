# Page-replacement save control failed before a guest could run

Recorded from `results/px3-xsaveopt-page-replacement-20261010-01/`. The runner froze native module/build sources at b809cfaaf37b and invoked Kbuild to prepare an XSAVEOPT page-replacement control. [Failed build](px3-xsaveopt-page-replacement-20261010-01.failed-build.csv) retains the original commands and diagnostics. A printk `%llu` argument was pteval_t, which these configured headers define as unsigned long; GCC's format check failed under warnings-as-errors. The compiler rejected the module, so this attempt supplied no KVM execution or saved-state result. No diagnostic warning was suppressed.

The later [second run](px3-xsaveopt-page-replacement-20261010-02.md) casts the reported PTE value to the expected u64 type. Current assessment: this is a host reporting-type mismatch, separate from the physical-page/history question and from verifier semantics. Frozen source/header archives and the failed build remain compressed. The [completed producer assessment](../../../experiments/proto/archive/native-abi/xsaveopt-page-replacement/analysis.md) covers both attempts and the [existing PTE format lesson](../../lessons/pte-value-print-format-type.md) now retains this recurrence. The completion hold is released; raw still awaits the age limit.


Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
