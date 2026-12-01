# A saved-verdict audit retained entire decoded archives

An offline verifier audit can consume gigabytes even when its required unit is one complete verdict record. Decoding each archive twice and retaining all decoded triplets increases host memory without adding compiler work or new stock evidence.

## What happened

On 2026-10-10 [0f5025eba](https://github.com/eunomia-bpf/ebpfos/commit/0f5025eba635b6da2fa5e5cbf1ee5c1dc1461f21) published the [full saved-stock audit comparison and CSV](../history/wk-runs/wk-20261010T132432Z-stream-audit-control.md). Its input is completed `110731`, with 20,965 original and 328 auxiliary outcomes. Both host arms reproduce 13,896 compiled, 2,866 own-body admitted and 2,659 closure-complete, all 14,023 loads in nine archives and the six-round closure fixed point. All 42,069 actual raw members, containing 2,958,640,455 decoded payload bytes, match by name, size and bytes/hash. Retired load objects are absent, so this is saved-key/raw equality rather than a new object-body byte audit.

Peak process RSS is 6,879,800 KiB for the previous reader and 4,655,080 KiB for the streaming reader, a 2.122-GiB reduction. Full instrumented clocks are 82.482899 and 83.064021 seconds. This one sequential pair runs amid other workstreams' activity; warmup and host contention limit speed attribution. It establishes no speedup, changed-rule latency or admission gain. Raw `results/wk-20261010T132432Z/stream-audit-control/` retains sources, full member tables, failed and corrected comparison attempts and host tests. No compiler or new KVM call occurs. [Same analysis/CSV](../history/wk-runs/wk-20261010T132432Z-stream-audit-control.md).

## Root cause

The same allocation remained in report refresh after the audit repair. The [full saved-report control and CSV](../history/wk-runs/wk-20261010T155611Z-report-stream-control.md) compare all 21,309 published rows, including dependency arrays, 14,075 complete loads, 42,225 selected members containing 2,901,101,657 decoded bytes, and 5,905 named evidence records from completed `155611`. Both readers reproduce 13,932 compiled / 2,909 admitted / 2,695 closure-complete, identical full row-hash/member manifests and serialized named evidence, and the same closure set. Peak RSS drops from 7,511,824 to 2,096,412 KiB (5.165 GiB), while complete instrumented clocks are 170.164704 and 171.886490 seconds: again no measured speedup or typical incremental-rerun claim. Raw `results/wk-20261010T155611Z/report-stream-control/` retains sources, compressed logs and manifests; 116 WK host tests pass. No compiler or fresh guest is invoked. This prior-plugin replay remains distinct from the canonical counts and the continuing current-source batch.

The old [audit reader](../../tools/eval/whole_image/audit.py) first decompressed each whole archive to check its gzip footer, then read it again and retained every decoded record. The corrected reader yields a triplet after all three members arrive, releases completed records and keeps only interleaved pending records. It drains the remaining gzip stream after tar end so a trailing damaged footer still fails. This diagnosis and full comparison are recorded in [the producer report](../history/wk-runs/wk-20261010T132432Z-stream-audit-control.md); complete-process RSS also includes graph/report memory, not just archive payloads.

Report refresh retained both the archive's byte payloads and the parser's decoded log strings across all complete records. The shared reader now lives in [retention.py](../../tools/eval/whole_image/retention.py) and is used by both audit and [report.py](../../tools/eval/whole_image/report.py). The report applies the existing parser per complete triplet; stable load-ID attribution still happens after parsing. New report controls retain named successes from an interleaved failed load and reject damaged data beyond tar EOF, alongside the existing incomplete-retry controls. The full comparison uses untrimmed row dictionaries; its RSS reduction is not inferred from a smaller input projection.

## Previous-gradient retention recurrence, 2026-10-10

The audit still materialized every previous per-function dictionary just to
compare compiled, admitted and closure-complete source names. Its dependency
arrays duplicated most of the retained memory. The [complete saved-audit
control/CSV](../history/wk-runs/wk-20261010T181917Z-audit-gradient-control.md) streams that baseline
through the report's existing name-set comparison instead. Both host arms
reproduce all 14,117 real saved stock loads, 1,114 named rejection records,
7,128 raw compiler failures, full cause/blocker ranks, six closure rounds and
the exact +32/+6/+3 named delta with zero losses. Raw
`results/wk-20261010T181917Z/audit-gradient-control/` retains sources, expected
and actual records and the control; no compiler or fresh guest is invoked.

Complete-process peak RSS is 8,006,616→6,060,612 KiB,
and the single sequential host clocks are
163.819734→152.225682s amid active shared work.
This measures memory reduction, not a typical incremental-rerun speedup;
the full single-plugin observation remains 25.34 minutes. All 117 WK host
tests pass, including archive/bundled-history named deltas and a damaged
footer after the selected source name. Current raw rows remain complete;
only the audit's previous-comparison retention changes. This recurs within
the existing whole-input retention problem and adds no new verifier rule.

## Options and trade-offs

Keeping an entire decoded archive simplifies later access but increases memory and repeated decoding. Streaming complete records reduces that storage at the cost of pending-record bookkeeping; incomplete killed-loader records still need the existing retry handling. Stopping at tar end alone could miss a bad gzip trailer, so the reader must finish the compressed stream. A faster diagnostic that drops members or changes named attribution would not preserve the measured evidence. These Python audit choices change no Linux semantics, BPF bodies, stock rules/budgets or runtime performance. They fit [Design P9 and Measurement](../../docs/design.md): reuse exact retained evidence and measure host costs separately from incremental compiler time.

For the previous-run comparison, retaining three sets of source names is
sufficient for gained/lost admissions and closures; retaining each prior row's
full dependency arrays adds memory without changing that question. A set-only
projection is unsuitable for the current graph/closure audit, which still
needs its complete rows. Sharing the streaming reader costs less duplicated
orchestration and retains direct/archive/bundled-history handling, at full-stream
decoding and validation cost. [The selected patch and controls](https://github.com/eunomia-bpf/ebpfos/commit/e139739f68b885b8ffb50ad4118b23eb845562ed)
check actual named sets and a damaged trailing gzip footer even after the
selected name. The measured RSS reduction belongs to this host audit; it
neither relaxes verifier checks nor demonstrates kernel runtime speed or the
few-minute whole-image target. [Complete saved-input comparison/CSV](../history/wk-runs/wk-20261010T181917Z-audit-gradient-control.md).

## Decision and rule location

Streaming is shared by WK's offline audit and report. The first control retains 53 passing batch tests; the report extension retains 116 passing WK host tests, including interleaved/incomplete triplets, concatenated gzip boundaries and corrupt/truncated footers. Those controls and full saved-run equality supply host evidence, not fresh KVM execution. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the existing raw-retention and honest-scope rule; no new verifier gate is added.

## Notice it early

Measure complete-process peak memory and archive decode passes, and inspect how long completed records remain live. Compare all named verdicts and members with the old reader. Retain failed instrumentation separately, and test damaged trailing data beyond tar's end marker.

Before keeping prior row dictionaries, identify whether the consumer needs
their graph or only name membership. Check named gained/lost sets as well as
totals, and keep current-row audits complete. The
[previous-gradient control](../history/wk-runs/wk-20261010T181917Z-audit-gradient-control.md)
demonstrates why the two consumers need different retained data.

## Related lessons

[Repeated archive compression](cached-log-recompression.md), [concatenated gzip reader](concatenated-gzip-tar-stream-reader.md), [file-object input names](tar-file-object-lost-input-name.md), [offline reuse](offline-cache-validity.md).
