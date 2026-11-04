# Bitmap-shift closure failure audit — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Headline unchanged: 67/21,462 (0.3122%).** U `f3043d3f` emits three
original source bodies in one private fixture; zero are admitted or running
in that fixture. No generally handled idiom or complete subsystem follows.
The 34 successful selections/62,528 paired cases remain unchanged.

Later evidence: [COUPLED-SHIFTS.md](COUPLED-SHIFTS.md) joins a newly admitted
variant with a guarded coupled-exit rewrite and standard no-LSR codegen. The
counts and failures below remain historical evidence for the earlier variants.

| Object variant | Source bodies emitted | Stock admission | BPF cases | First failure |
| --- | ---: | --- | ---: | --- |
| Before clearing expansion | 0 | No object to load | 0 | Compiler write-contract: constant extent required |
| Default clearing prototype | 3 | Rejected | 0 | Source shift-right upper-word read outside map allocation |
| Diagnostic no-LSR | 3 | Rejected | 0 | Source shift-right lower-word read outside map allocation |

The source roots are `__bitmap_shift_left`, `__bitmap_shift_right` and
`__bitmap_complement`. Both rejected objects compose all three roots with
the same private-buffer driver. Default rejection repeats in the producer's
execution guest and its canonical admission guest; it counts once. The no-LSR
object is a second rejected variant of that fixture. These add two ledger
rows (12→14), not six independent source-function rejections. All fourteen
recorded object/context failures first fail at load.

The initial observed compiler error is:

It occurs in the write-contract pass before codegen. M2 corrected the producer
report's backend attribution. The prototype subsequently uses LLVM's standard
dynamic memset expansion and emits all three roots; source word loops and
the shared private fixture still need stock proof. No clearing-store admission
is established independently by a program rejected at a source read.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-shift-rejection-round-20261007.tar.gz (record)](../../archive/history/data/m2-shift-rejection-round-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#shift-rejection).
