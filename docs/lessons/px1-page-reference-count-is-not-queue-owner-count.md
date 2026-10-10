# A total page reference count is not a count of pipe owners

The first host extractor for the
[tee lifetime prototype](../../experiments/proto/tee-pipe-buffer-lifetime/README.md)
assumed that a spliced file page began with exactly two references: cache and
original pipe. The native guest had passed all 96 cases, but the extractor
rejected row 48 because its actual initial count was **3**, rising to **4**
after `tee`. All 48 file-backed seeds had this initial count in the saved run.

The corrected extract uses the measured baseline and checks the increment
caused by duplication. Closing the original pipe removes one reference; in
the 24 file-backed duplicates, closing the source removes two. After both
closures the survivor has one reference, which remains through an actual RCU
grace period until the queued buffer is consumed. The guest code already tested these transitions
without assuming a fixed initial file-page count and needed no change.

Kernel holders include more than cache and pipe objects. Shmem adds a cache
reference and schedules LRU insertion; `__folio_batch_add_and_move` also takes
a folio reference until its batch is processed. This is a plausible source
of an extra initial holder. The experiment did not instrument LRU membership,
so it does not identify every initial holder from the total count alone.
Measure the relevant operations' changes and retain observed totals rather
than assigning every reference to a guessed logical owner.

[Analysis and CSV](../../experiments/proto/tee-pipe-buffer-lifetime/analysis.md)
cover `results/px1-tee-pipe-buffer-lifetime-20261010a/`, including a host-failure
record with actual 3 versus assumed 2. The unchanged failed extractor and
captured failure log are retained compressed with the native evidence. The
host error caused no native rerun and is not a failed KVM execution.
