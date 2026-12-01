# Repeated early diagnostics left later small archive members unreported

A compact extract can reach its size limit on repeated early diagnostics while later small members contain useful summaries. The limit describes incomplete reading or selection; it does not make later outcomes absent, erase earlier failures or turn a saved summary into raw execution evidence.

## What happened

On 2026-10-10 [e4555247](https://github.com/eunomia-bpf/ebpfos/commit/e45552473a8b66ed30e5bb25e59590ecd9f762cc) reread `results/p-asm-avx-opt-probes-20261007.tar.gz`. Its earlier extract reached the key-data cap with repeated codegen diagnostics. A raw reread appends 15 fields from a later SSE summary, two passing one-test host suites and a ten-iteration unrolling remark. The [published analysis](https://github.com/eunomia-bpf/ebpfos/blob/e4555247/docs/history/data/p-asm-avx-opt-probes-20261007.tar.gz.md) and [CSV](https://github.com/eunomia-bpf/ebpfos/blob/e4555247/docs/history/data/p-asm-avx-opt-probes-20261007.tar.gz.key.csv) retain the original cap limitation and AVX stack-limit/native-pilot failures. The linked extract preserves that recovery; the later numbered refresh is a different publication. The SSE fields report 1,024 pairs and canonical admission for a separately analyzed private-buffer control; this archive has no SSE guest log with which to repeat the comparison. Empty codegen logs remain unclassified as success. No new guest run or generic reader repair is claimed.

## Root cause

The source record identifies the cap and absent later logs. Inference: spending most of a shared extract budget on repeated early text made useful small later members easy to miss. Exact appended members/coordinates establish this recovery, not the number of all historically affected archives. Outcome classification and extraction coverage are separate.

## Options and trade-offs

Keeping an explicit capped result is honest but leaves retained evidence unread. Increasing every extract without bound consumes disk and violates the small-key-data requirement. Compact per-member diagnostic counts could reserve room for other observations, but must retain repetition counts and source coordinates; this commit does not implement that general policy. Rereading the retained small members repairs this record at modest orchestration effort while raw remains available. No Linux, stock-verifier or runtime behavior changes. This fits [Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md); a recorded summary retains its original evidentiary scope.

## Decision and rule location

The linked data analysis owns the reread and its remaining limit. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns analysis/CSV publication before raw deletion. The generic [result reader](../../scripts/results-records.py) owns selection limits; no new product gate or blanket success inference follows.

## Notice it early

Compare regular-member inventory with members represented in a capped extract, including short late logs. Preserve failed attempts, aggregate repeated text only with exact counts, and distinguish a reported summary from its underlying guest evidence. Retain raw while any explicitly limited observations need review.

## Related lessons

[Repeated diagnostic growth](repeated-diagnostic-extract-growth.md), [bounded previews](bounded-log-previews.md), [missed host summaries](host-test-summary-extraction.md), [outcome columns](result-outcome-column-selection.md), [publication before deletion](raw-retention-before-data-publication.md).

The retained [switching-operation dependency record](../history/data/m2-switching-operation-closures-20261007.tar.gz.md) supplied another cap case: its original extract stopped partway through a saved outcome snapshot. The adjacent structured CSV now retains scalar fields from all saved JSON members and the saved JSON report; large dependency/name lists retain lengths. Report membership counts match the operation records, with null complete-closure sizes and every recorded envelope open. This repairs historical reporting without extending the frozen switching obligations, changing the runtime/model or adding an execution result.

The [copy-round](../history/data/m2-copy-round-20261007.tar.gz.md), [masked/Blake](../history/data/m2-masked-blake-round-20261007.tar.gz.md) [module-store](../history/data/m2-module-store-round-20261007.tar.gz.md) [fill source-effects](../history/data/m2-fill-source-effects-round-20261007.tar.gz.md) [bitfield-update](../history/data/m2-bitfield-update-round-20261007.tar.gz.md) [refcount increment](../history/data/m2-refcount-inc-round-20261007.tar.gz.md) [FIFO record](../history/data/m2-fifo-record-round-20261007.tar.gz.md) [key erasure](../history/data/m2-key-erasure-round-20261007.tar.gz.md) [byte FIFO](../history/data/m2-kfifo-round-20261007.tar.gz.md) and [inline-source](../history/data/m2-inline-source-round-20261007.tar.gz.md) records combined the cumulative cap with skipped large JSON files. Their recovery completely parses the saved JSON and consumes selected tables and text streams, preserving key data through adjacent CSV pages. Existing observations remain in the original extract; larger graph/name lists are summarized and repeated statements retain counts and source coordinates. Resolving only the large-JSON skips would have left the cap unresolved. This is historical extraction, without a new compiler, verifier or guest run.
