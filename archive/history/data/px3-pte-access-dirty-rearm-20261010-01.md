# PTE probe build stopped on an integer print-format mismatch

Recorded from `results/px3-pte-access-dirty-rearm-20261010-01/`. GCC 13.3.0 builds native probe source against frozen x86-64 `b809cfaaf37b` headers. The [host diagnostics](px3-pte-access-dirty-rearm-20261010-01.build-attempt.csv) preserve `%llu` expecting `unsigned long long` while `pte_val(original)` supplies `pteval_t`, an `unsigned long`. Warnings-as-errors stop module compilation; no KVM invocation or PTE operation completes in this attempt.

Current assessment: equal integer widths do not supply matching C format types. Casting only the displayed value repairs the host build without changing PTE behavior or disabling the warning; see the [format lesson](../../lessons/pte-value-print-format-type.md). The separately recorded [completed control](px3-pte-access-dirty-rearm-20261010-02.md) and [producer report](../../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/README.md) supply the guest observations. This failed build must not inherit their execution results.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
