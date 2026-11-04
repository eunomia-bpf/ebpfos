# File-assembly obligations in subsystem closures — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Headline unchanged: 101/21,462 confirmed closure-complete.** No new compiler/admission/execution result is inferred. Complete subsystem admissions / concurrent KVM switches remain **0/0**.

This joins the original read-only LLVM census and the candidate MC dependency envelopes with P-ASM's structured original-image file-assembly census. The sets have exactly the same 497 image names without IR definitions; source aliases and names reached only in inline assembly are retained separately. The current persistent ELF discrepancy remains. P-ASM extracts the ELF from the pinned image and uses its saved linker-map extents; this report does not replace the ELF or denominator.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [Saved FIFO analysis and CSV](../../archive/history/data/m2-fifo-record-round-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#file-assembly).
