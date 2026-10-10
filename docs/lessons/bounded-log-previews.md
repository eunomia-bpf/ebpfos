# Head and tail previews omitted the middle of diagnostic logs

An evidence extract can omit a decisive failure while retaining the complete raw log. Searching only the beginning and end of a log is not a complete search of its diagnostics, and line numbers in that preview are not original source coordinates.

The oldest retained [October 1 planner record](../history/data/p-planner-20261001.tar.gz.md) later exposed a different size boundary: one selected summary line exceeded the per-record scalar limit. A sequential read recovered its planner fields and complete printed counter into a [supplemental CSV](../history/data/p-planner-20261001.tar.gz.diagnostics.csv), without replacing the earlier extracts or rereading their compiler outputs. The historical writer and committed table establish that its printed taxonomy is actually a composition-edge counter; the [counter lesson](planner-taxonomy-reused-counter.md) records that defect. The original reader-limit observation remains historical metadata, while the current recovery resolves the hold. No generic reader change, compiler run or guest execution followed.

## What happened

On 2026-10-10 [cd117a69](https://github.com/eunomia-bpf/ebpfos/commit/cd117a69) changed the data extractor's log handling. Its prior implementation read selected text up to 2 MB, then reduced nonstructured text above 12,000 characters to the first and last 6,000 with an omission marker. The repair retains selected `.log`/`.txt` contents in full within that existing size bound and marks inspection version 2. New analyses identify source-line coordinates; older extracts explicitly retain preview coordinates. Evidence is the [exact script revision](https://github.com/eunomia-bpf/ebpfos/blob/cd117a69/scripts/results-records.py) and [retained data index](../history/data/INDEX.md).

The omitted region follows directly from the recorded slicing code. Inference: any failure occurring only there could disappear from the key-data extract. This lesson does not claim a named run's verdict changed or that all old previews have been re-extracted; no archive control was rerun by this lane.

## Root cause

The same bounded preview served as both a readable inspection aid and the input for diagnostic extraction. The omission marker disclosed truncation but did not recover middle-of-log facts. A retained raw archive makes recovery possible, rather than making the extract complete.

## Options and trade-offs

Head/tail previews are cheap and useful for browsing but require explicit incomplete scope. Reading supported small logs in full increases temporary text memory modestly and preserves all their candidate diagnostic lines. Streaming a larger log with source-line counters can retain selected facts without installing it on disk, at greater parser effort; size-limited skipped members must stay explicit. Copying whole archives would spend shared disk and risk duplicating canonical inputs without solving extraction semantics. These reporting choices leave Linux code and stock acceptance unchanged and support [Design Measurement](../design.md); no product performance gain follows.

## Decision and rule location

[The extractor](../../scripts/results-records.py) owns supported member sizes and coordinate descriptions. [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns committed analysis/extracts and raw retention. Complete logs within a bound are not a claim of complete archive coverage or a new execution result.

## Notice it early

Inspect whether the diagnostic parser consumes full members or a display preview. Keep the omission marker and coordinate kind with old extracts. Compare any suspected missing diagnostic against its retained original source line before attributing an empty report to experiment success.

## Related lessons

[Sequential archive adapters](streaming-tar-text-wrapper.md), [guest output attribution](interleaved-serial-records.md), [partial verifier scopes](partial-stock-cohort-scope.md), [first emitted failure](first-emitted-failure-attribution.md).

## Follow-up: large logs and empty tables

The data review subsequently found multi-megabyte guest logs that the 2 MB reader skipped. Inspection version 6 streams complete `.log`/`.txt` members, retaining selected verdicts, failures and measurements with original line numbers. JSON has a separate 32 MB bound; unsupported large structured members still keep their raw archive. Empty tables contain zero data rows and do not require an invented header. Old records are reread where their raw remains; no fresh execution follows from this report repair. Register/instruction trace lines are filtered during streaming rather than copied into small CSV shards.

A retained [October 7 assembly-dependency record](../history/data/m2-assembly-dependencies-20261007.tar.gz.md) still carried its original 2 MB skip for a 14,698,532-byte JSON member. A later full in-memory parse recovered exact site/transfer/flag counts within the newer structured-text bound and agreed with the separately saved summary. The adjacent CSV preserves those aggregates; the overlapping parser/template flags remain visible. A newer reader bound does not retroactively inspect an old skipped member. This is historical measurement-only evidence, not a fresh census, execution or admission gain.

The reread is dated 2026-10-10, [4d0d3806](https://github.com/eunomia-bpf/ebpfos/commit/4d0d3806). It recovers 32,837 inline sites in 7,566 functions and 2,150 call-containing sites in 1,515 functions. Parser failures affect 16,745 sites and unexpanded templates 21,887; these categories overlap. Agreement with the retained summary is a data-consistency check, not validation of lifting or stock acceptance. The [analysis and neighboring CSV](../history/data/m2-assembly-dependencies-20261007.tar.gz.md) preserve original skip scope and exact distributions; linked historical consumers still require raw retention.

Further retained-data review parsed the previously skipped JSON in the [entry-frontier record](../history/data/m2-milestone-entry-frontier-20261007.tar.gz.md), [pipe-view record](../history/data/m2-pipe-views-20261007.tar.gz.md) and [HChaCha/event join](../history/data/m2-hchacha-event-join-20261007.tar.gz.md) in memory. Their adjacent structured CSVs retain saved scalars, collection lengths and explicitly overlapping row aggregates. Full graph/witness lists remain summarized; candidate snapshots and legacy/scoped fields are not merged into current WK coverage. The original reader size skip is resolved, with no new census, guest execution or general parser change.

The retained [borrow-write snapshot](../history/data/m2-borrow-write-round-20261007.tar.gz.md) and [clone-write snapshot](../history/data/m2-clone-write-round-20261007.tar.gz.md) supplied the same size-skip case. Their adjacent structured CSVs now preserve saved closure/milestone fields, including qualified names, explicit null complete-closure sizes and collection summaries. Barrier and membership consistency checks retain each original snapshot separately; overlapping row aggregates and historical fixture fields add no current WK admission. This record-only reread resolves the raw hold without a new source census or execution.

The retained [October 3 BPF function-layout diagnostic](../history/data/m3-bpf-align-20261003.tar.gz.md) exposes a long strace record skipped by the reader. A targeted complete-text read recovers the selected syscall load's scalar attributes across interleaved clock output; the supplemental CSV preserves EINVAL and the guest function-info rejection without copying the instruction dump. Initial subprogram offsets and an alignment hypothesis are distinct from the actual refusal. The original skip note remains in the earlier extract, while this recovery resolves the hold without a generic parser change or guest/compiler rerun.

The [CORE storage-write inspection CSV](../history/data/sc-core-write-provenance-20261009.tar.gz.inspection.csv) exposed a CSV field boundary even though the whole extract met the file limit: Python’s default CSV parser rejected the complete `effects-delta.json` object with `field larger than field limit (131072)`. Splitting its `removed` and `added` arrays into records keyed by their original array index preserved every value; reconstruction matched the saved JSON and the default parser read the result. A small CSV file can still contain an unreadably large field. This is a reporting repair, with no new compiler or guest execution.

The [October 8 cache-MC record](../history/data/p-cache-mc-20261008.tar.gz.md) also retained raw after its original key extract overflowed the single-file budget. The recovered CSV pages preserve every saved structured observation, failed control and guest execution record while keeping each page small; the original extract and its historical warnings remain intact. The four fixture-table schemas are separately recovered from saved writers and exact historical tables. Splitting the extract removes a reporting hold without rerunning the compiler, enlarging canonical WK coverage or counting the initial and separately archived final family twice.

The [October 8 local-exchanges record](../history/data/p-local-exchanges-20261008.tar.gz.md), [local-arithmetic record](../history/data/p-local-arithmetic-20261008.tar.gz.md) and [DF reporting record](../history/data/p-proof-df-20261008.tar.gz.md) retained historical extractor warnings at the 900 KB threshold although their committed key extracts satisfy the repository's 1 MB limit. Review preserved the original CSVs, resolved each archive's four table-schema notes from saved writers and exact historical tables, and placed complete small summaries/source and any retained stock logs in adjacent recovery CSVs. An extractor's internal threshold is not itself a reason to keep raw once the repository limit and evidence requirements are met; neither an empty final log nor assembly-site reductions establish a new admission or executed family comparison.
