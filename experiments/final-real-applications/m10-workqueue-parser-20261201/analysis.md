# M10 stock workqueue event decoding

RQ4, original todo 8. The standalone retained-record reader recognizes
`work struct=ID` on queue events, but its previous expression does not
recognize `work struct ID:` on stock execute-start/end events. Frozen
kernel c6426300d8's include/trace/events/workqueue.h prints these distinct
forms at lines 46, 100 and 126. This is a host decoder correction; guest
instrumentation, components, images and measurement settings stay unchanged.
No admission or publication path calls this reader.

The completed original-trace redecoding is recorded in
[redecode-2532-2533](redecode-2532-2533/analysis.md): selected-origin
unfinished counts become 0/0 after recognizing 96/118 workqueue completions.
Original operation streams are byte-identical, all old timer fields match,
and the remaining global peer/unknown timers are retained as 4/5.

The subsequent [callback context read](callback-context-2536-2537/analysis.md)
identifies all 179/204 rows labelled operation-owned as scheduler timers:
hrtick 10/9 and tick_nohz_handler 169/195, all expiring in hardirq context.
Their existing PID/open-operation join is a temporal association, not an
application-request ownership or callback-composition witness. All original
fields/counts remain retained beside this source-line interpretation.

The correction accepts the space-delimited execute token as well as the
existing equals/colon forms. It changes no operation-version pairing,
scope rule, timer format or runtime acceptance condition.

## Retained real-record validation

The old reader source is loaded in memory from revision bc58731eec, with
its SHA256 recorded in summary.json. The old and corrected trace_message
functions read the same actual stock events from the completed Native 2528
and AOT 2530 serial captures. These are ext4 application observations on
the frozen image, used here as real format inputs rather than a new M10
measurement population.

| Input | Queue / start / end events | Old recognized start / end | Corrected recognized start / end |
|---|---:|---:|---:|
| Native 2528 | 1804 / 1804 / 1804 | 0 / 0 | 1804 / 1804 |
| AOT 2530 | 1726 / 1726 / 1726 | 0 / 0 | 1726 / 1726 |

All 10,590 stock events decode with their original kind and printed work
identifier; field disagreement count is zero. The existing independent
stock interval reader pairs 1804/1726 complete triples, with zero decoded
unmatched/pending/running records in these captures. This is finite format
validation, not complete trace coverage or M10 work-scope attribution.
The original input hashes and six physical-line examples remain here.

The ten existing operation_record_controls pass. The first invocation
from stdin fails because multiprocessing spawn cannot reload `<stdin>`;
the diagnostic is retained in control-invocation-1.json. Invoking the same
existing controls with python3 -c succeeds, with no test or source changes
for that invocation correction. No new test cases are added.

## Meaning of the existing M10 completion rows

Every existing work_completions.jsonl.gz row from the original Native 1372
and AOT 1374 export is reread, preserving its work identifier and recorded
crossed_cycles. The rows have these observed kinds:

| Original job | Exported hrtimer completions | Exported ordinary workqueue completions | hrtimer completions crossing an update | Operation-owned crossing subset |
|---|---:|---:|---:|---:|
| Native 1372 | 164611 | 0 | 5807 | 179 |
| AOT 1374 | 168831 | 0 | 5980 | 204 |

Thus the published crossing-completion values in those exports describe
hrtimer rows. Zero exported ordinary-workqueue rows does not establish
zero ordinary work execution. This initial exported-row recount did not identify how many of
the recorded 96/118 unfinished selected items the format correction would
resolve. It did not re-decode the original high-frequency captures;
the subsequent original-trace results are linked above.

The original M10 operation denominators, zero observed mixed-operation
counts, completion rows, unfinished counts and source analyses remain
unchanged. The new table supplies the previously unstated completion-kind
scope. Callback composition inheritance, physical retirement and complete
deferred-work completion remain separate gaps.

## Original trace availability

The transport manifests point to the original run-output archives under
the raw tree, and commit 6972cc3325 records that split transport parts stay
in that raw tree rather than the current Git tree. The two original archive paths
and local part files are absent in this checkout. A read-only SSH probe to
will times out at connection setup; no guest or remote command runs.
source-availability.json records the exact paths and observed diagnostic.

A subsequent historical-object lookup finds all four transport blobs in
commit 6972cc3325's parent, and all four objects are present locally. Their
sizes exactly match the original manifests: Native 122,222,779 B and AOT
110,513,432 B. The SSH failure therefore does not block a local restoration.
Two independent host-only jobs restore these exact archive bytes, extract
only the original trace/probe/stats members with the original outer gzip
wrapping, then invoke the existing corrected reader with its original
inputs. The original current-tree paths and old reports stay unchanged.
The reader now additionally exports unfinished rows with their queued/running
state and source location, supplying the identities behind any remaining
count. This adds report data rather than an acceptance condition. Both
original-trace jobs now return 0, with 96/118 ordinary workqueue completions
and zero selected-origin unfinished items. Historical reports remain
unchanged beside the corrected outputs. No new guest runs. The current host
read has zero CC/LD/AR steps; paper and published numbers stay unchanged.

Reproduce with `PYTHONPATH=. python3` followed by this directory's read.py
and `--old-revision bc58731eec`; the dry run resolves both real event inputs.
