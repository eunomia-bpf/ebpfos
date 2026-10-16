# Transaction continuity during streaming and controlled publication

All36 loaded requests in the three compiled guests are fully spanned by
their record streams; every request has at least one retained transaction
block peak overlapping it. Data and counts remain correct. Of36 requests,33 change the selected version and three repeat version1
as an unchanged control after warm-start. Ordinary changed-
request medians are32.02/16.01ms, with ranges22.51–48.30/5.93–20.17ms.
The six controlled-publication request medians are8.57/3.22ms per ordinary
guest. Controlled whole-transaction medians are14.48/3.29ms, maxima40.37/29.03ms;
native same-protocol medians are37.5/33.5us, maxima684/140us. These include
deliberate synchronization and control work, not isolated publication time.

Raw: `results/ev-eval-20261016-15/`.
[Requests](live-record-requests.csv), [changed/no-op summary](live-record-summary.csv), [loads](live-record-loads.csv),
[stream intersections](live-record-overlap.csv), [heartbeat](live-record-disruption.csv),
[client transaction phases](../usefulness/live-record-events.csv).

The first stage streams1,048,576 transactions during twelve loaded272-entry
updates and BusyBox. Exact transaction block maxima and one systematic sample
per64 transactions are timestamped on the same guest clock as requests.
The extract records whether the stream fully spans each request and which
recorded block peaks overlap it. A block's largest transaction may lie outside
a request even when another transaction overlaps it; maximum_recorded_overlap_
peak_ns is therefore only the maximum among the retained overlapping peaks.
It is not an all-transaction maximum for that time window or causal attribution.

The next six publications occur while the same client waits in userspace
after mprotect(RW), before committing and calling mprotect(R). Two faulty
admissions occur in these open transactions. The seventh open transaction
crosses native rollback. transaction_ns includes explicit pipe/scheduling,
load/publication and entry-inspection pauses; wait_ns includes the deliberate
wait. The rest of the work resumes on the same table. Native controls use the
same exchange with no code publication. These pauses are not ordinary request-
free transaction latency or isolated kernel stop time.

Admission durations include object preparation/authority/JIT. Loaded-request
durations combine transport, native text patching and publication. The existing
manager retains old graphs for suspended frames; these observations establish
no full stack drain, physical retirement, arbitrary state undo or layout migration.
