# Live switching while the same callers continue

Six primary compiled boots issue 96 retargets and 96 unchanged selections;
192/192 intersect update blocks, 147 on all four CPUs.
Three native boots supply 96 scheduling markers, not binding requests.
[Every request](catalog-memory-requests.csv), [summaries](catalog-memory-request-summary.csv).
Ordinary retarget medians span 1.483–1.793 ms;
maximum 21.297 ms. Unchanged
medians span 8.080–11.151 us; maximum
40.561 us. Request timers include map
update, program test run, result read and journal flush. They do not isolate
publication or stopped-CPU time. Native markers omit that transport.

Every timed operation retains interruptions. Largest ordinary complete-stream
pair costs are 11.355 ms native, 18.294 ms unchanged
copies and 16.267 ms policy. One long pair may intersect multiple
requests; those are not independent pauses or switch-only causal costs.
[Maxima/endpoints](catalog-memory-worker-latency.csv), [sparse samples](catalog-memory-sample-latency.csv).

Six actual native-restoration requests take
120.395–143.345 ms while all callers
remain live. The same allocations complete at least
444,096 updates after restoration before
STOP. [Restored work](../safety/catalog-memory-restored-work.csv).
Twelve active faulty admissions have separate timing/work windows; neither
admission nor restoration request latency is stopped-work duration. Frame
drain, physical reclamation, effect undo and layout migration remain open.
Single-entry timing here does not establish a scaling curve against the
separate 282-entry experiment's different workload.
Raw: `results/ev-eval-20261016-35/`. [Runner](../catalog_memory_run.py), [reader](../catalog_memory_report.py).
