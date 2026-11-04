# Reader-history client build rejected before the guest

Recorded from `results/px1-rollback-consumed-pipe-20261010a/`. A native pipe-rollback experiment stopped in its G++ 13 client build. The saved failing client appends a pipe read directly into `final.data + final.bytes`, with count `sizeof(final.data) - size_t(final.bytes)` and only checks the accumulated size afterwards. The retained directory contains that source and the build log, with no guest console or completed workload.

The [diagnostic extract](px1-rollback-consumed-pipe-20261010a.diagnostics.csv) preserves the fortified-read destination-bound error under `-Werror=stringop-overflow`. The [attempt record](px1-rollback-consumed-pipe-20261010a.attempt.csv) identifies the stopping stage. An after-the-read assertion did not establish the pointer/count bound before the operation; no runtime overflow was observed.

The producer's [analysis](../../../experiments/proto/archive/runtime/rollback-consumed-pipe/analysis.md) and [buffer-bound lesson](../../lessons/px1-reader-history-buffer-bound.md) distinguish this failure from the corrected [guest attempt](px1-rollback-consumed-pipe-20261010b.md). That client uses a fixed temporary read buffer and checks remaining capacity before copying; warnings stay enabled. Current assessment: this is a host build failure, with no pipe workload, eBPF compilation or verifier verdict to infer from the later successful run.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
