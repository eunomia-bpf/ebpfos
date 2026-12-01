# Original M10 captures with stock workqueue execution records

RQ4, original todo 8. Host-only jobs 2532/2533 restore the unchanged
Native 1372/AOT 1374 archives from local historical Git blobs and decode
their original four-CPU traces with the corrected workqueue parser.
The recorded 96/118 unfinished selected-origin items now have complete
ordinary-workqueue execution records; corrected selected-origin unfinished
counts are 0/0. Historical reports remain at their original paths.
No guest, image, component, benchmark or measurement setting changes.

| Observation | Native 1372, reader 2532 | AOT 1374, reader 2533 |
|---|---:|---:|
| Successful policy updates | 4000 | 4000 |
| Complete selected two-function operations | 816749 | 656769 |
| Observed mixed operations | 0 | 0 |
| Observed peer entries into marked functions | 0 | 0 |
| Original operation stream byte-identical | true | true |
| Existing hrtimer completions | 164611 | 168831 |
| Newly decoded ordinary workqueue completions | 96 | 118 |
| Total selected-origin completions | 164707 | 168949 |
| Completions crossing an update | 5808 | 5981 |
| Temporal operation-associated crossing subset (legacy operation_owned field) | 179 | 204 |
| Historical selected-origin unfinished count | 96 | 118 |
| Corrected selected-origin unfinished count | 0 | 0 |
| All-scope remaining queued items | 4 | 5 |
| Four-CPU loss-counter sum | 0 | 0 |

The full operation streams have equal decompressed bytes and SHA256 hashes
against the existing committed JSONL exports: Native 163376057 bytes,
SHA256 cd2f8ffbe8e23e5dbc90d0e81c318abd769cc9f07790a209ac7f1370d4f9b726;
AOT 131204185 bytes,
SHA256 ebd6f9cf494af8793a6158bbde3a55cc425054341c395851a082a6c91cb36aaa.
Every existing timer completion also matches on all historical fields:
333442 projected row comparisons, zero differences or leftover old rows.
Operation and timer observations are retained while the newly recognized
workqueue execution events resolve the earlier selected pending counts.

## Additional workqueue observations

The callback table records all 214 additional selected-origin completions:

| Recorded callback | Native | AOT |
|---|---:|---:|
| vmstat_update | 67 | 90 |
| flush_memcg_stats_dwork | 17 | 3 |
| vmstat_shepherd | 6 | 20 |
| neigh_periodic_work | 3 | 0 |
| neigh_managed_work | 2 | 4 |
| wb_workfn | 1 | 1 |

The per-image ordinary-work-completions.csv files preserve printed work
IDs, origin PID/scope, queue/start/end timestamps, raw queue message and
queue/start source part and line. Each image adds one vmstat_update
completion crossing an update (cycles 1422 and 1642). Those two records
have no operation_start_ns or origin_version: the scope-origin completion
count increases, with the operation-owned 179/204 subset unchanged.
Completion timing does not record a callback's composition decision.

The later [source-line context read](../callback-context-2536-2537/analysis.md)
identifies the 179/204 legacy operation-owned rows as hrtick 10/9 and
tick_nohz_handler 169/195, all expiring in hardirq context. The decoder
associates an open operation by the queue event's current PID; this does
not establish application-request ownership. The source records and all
counts are preserved, with this interpretation made explicit.

## Remaining items and observation limits

All nine remaining items are queued hrtimers with peer or unknown origin:
Native has three peer hrtimer_wakeup items and one unknown it_real_fn;
AOT has two peer hrtimer_wakeup items, two unknown hrtimer_wakeup items
and one unknown it_real_fn. No selected-origin item remains queued or
running under the existing reader's pairing model. The remaining-work
CSV/JSON retain every identity, origin PID/scope, original queue line,
callback and printed expires/mode fields. These items remain in the
global count; their later completion is unobserved.

The zero selected-origin terminal count uses the existing queue, cancel
and rearm model. It does not turn canceled or replaced schedules into
execution witnesses. Printed IDs and scope attribution remain the original
observation model. The decoder adds no object lease or physical-reclamation
measurement. Native retains its one boundary-orphan outer exit and the
already documented prefix operation outside the strict 816749 denominator.
AOT's count-based coverage field becomes observed, while both outputs still
report deferred-version inheritance and all-CPU quiescent pause as open.
These are finite instrumented results rather than a complete four-guarantee
proof. The 2000 cycles per image use two preloaded policies, distinct from
4000 cold component loads or physical retirements.

## Retained data and reproduction

Native archive bytes 122222779 and AOT bytes 110513432 exactly match the
original transport manifests. The four historical blob IDs, member byte
counts/hashes and restored trace/probe/stats paths remain in each
restore.json. Only raw observation members are materialized. Original
archives and uncompressed corrected outputs stay in the raw tree.

Changed completion streams, all unfinished rows, switches, gaps, summaries
and comparisons are retained here, compressed as data. Operation data
already exist byte-identically in the original reports, with the hash
comparison and both source paths recorded here. Both trace-reader jobs
return 0: Native 71.552827 seconds, AOT 62.185192 seconds. Their ended worker
logs contain zero CC/LD/AR lines.

Host report attempt 2534 returns 1 before reading inputs because the
standalone script initially lacks the repository import path. Its log is
retained. After that import-only correction and an exact CLI dry run, host
report 2535 returns 0 in 13.350752 seconds. Both report worker logs also
contain zero CC/LD/AR lines. Only host analysis is repeated; every original
guest and application result remains as recorded.
