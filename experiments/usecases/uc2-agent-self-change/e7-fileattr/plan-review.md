# E7 plan review

The initial review of the earlier effects-gated plan is historical and superseded by the operator's2026-11-04 instruction. E7 must not import, call, build or run verifier/. No earlier request for a forward-effects verdict applies now.

Fresh reviewer e7_fileattr_plan_review independently confirmed trace2 launch rc0,1,000 GETFLAGS calls and exactly1,000 fileattr_fill_flags<-ext4_fileattr_get lines, and the published rung1 verified receipt. The unchanged support-image comparison is local paired evidence, not stock superiority. Equal outputs or faster timings alone do not prove selected execution.

The revised review found a splice error in the unexecuted instrumentation/controller source: the end of trace_proof and main had been lost. That source was repaired before the code commit/new execution. It also confirmed no effects/verifier/ import or call in the revised run.py/shared preparation path, and that the published candidate has its added BUILD_BUG_ON removed. Temporary fentry instrumentation must end before timings, and measured execution, peer results and actual normal-verifier receipts must be reported.

Final read-only follow-up confirmed both repairs: complete per-PID tracing and detach, restored controller/main, paired timing and rollback, superseded old review, no effects/verifier/ dependency and no added BUILD_BUG_ON in the candidate. This was static review only. The working_during_admission_batches entry is a count even though times.csv's second column is named nanoseconds.
