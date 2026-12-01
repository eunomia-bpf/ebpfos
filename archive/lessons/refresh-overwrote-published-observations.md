# Refreshing absent raw replaced published observations

A report refresh can find no raw archive because its earlier analysis and CSV were already published before retirement. Replacing those records with a new absence marker loses accessible observations and can falsely say the raw was reread. Raw availability now and the evidence previously recovered are different facts. [Observed refresh](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a).

## What happened

On 2026-10-10 at 05:18 UTC, [3a338c64](https://github.com/eunomia-bpf/ebpfos/commit/3a338c64a0d6644cfed92e0522851b5ab45f817c) published recovered host-test summaries and removal-reference records. The [host extract](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-kfifo-final-host-tests-20261007.tar.gz.key.csv) records 311 tests, 44.558 seconds, OK, bounded models and a warning. The [removal analysis](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-native-replay-removal-20261007.tar.gz.md) and [extract](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-native-replay-removal-20261007.tar.gz.key.csv) retain thirteen consumer/removed-producer pairs and original scope. These are saved observations, not new execution.

After recorded raw retirement, [8509c584](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a) refreshed forty entries at 07:12 UTC. Both named `.key.csv` paths were deleted and their numbered replacements contain one `raw absent at inspection; no output reconstructed` record. The rewritten analyses nevertheless say the retained raw was streamed again and preserve no recovered key fields. The [frozen host replacement](https://github.com/eunomia-bpf/ebpfos/blob/8509c584/docs/history/data/u-kfifo-final-host-tests-20261007.tar.gz.001.csv), [removal replacement](https://github.com/eunomia-bpf/ebpfos/blob/8509c584/docs/history/data/u-native-replay-removal-20261007.tar.gz.001.csv) and [host analysis diff](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a) establish this regression. The host's preceding analysis explicitly records retirement after push `98bb4e37`; no lost raw read is claimed here.

The LS link check later found three stale `.key.csv` references. Two pointed to these absent-raw replacements; the third was a changed AVX extract layout. LS now cites the exact earlier published records where its claims were established, preserving dates and original limits. The surrounding data workstream's live analyses remain a separate repair scope. [Host-summary lesson](host-test-summary-extraction.md), [header lesson](headerless-result-tables.md), [capped-member lesson](extract-cap-hides-later-members.md).

The distinct [report-owned extract deletion lesson](refresh-deleted-report-owned-extracts.md)
records the later refresh that removed still-linked M2 core and verdict tables
while raw remained available. Its restoration and reader ownership/link repair
are separate from this absent-raw overwrite.

## Root cause

The replacement CSVs establish that no raw target was read. Inference: refresh treated current extraction output as a complete replacement for earlier evidence without distinguishing already retired input from a failed or newly inspected run. Reused prose then described a reread that its own absence record contradicts. [Replacement commit](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a).

## Options and trade-offs

Replacing every record from the latest reader is simple and erases these recovered facts. Keeping raw forever permits rereads but conflicts with shared-disk pressure and is unnecessary once analysis/key data are pushed. Preserving the published extract and adding current availability separately costs small reporting work, retains actual evidence and permits normal retirement. Immutable Git links immediately repair historical claims without copying raw or overwriting another workstream's work; they do not repair the live data index or reconstruct missing output. No option changes Linux semantics, stock acceptance or runtime performance. Accurate saved verdicts and diagnostics support [Design Measurement](../../docs/design.md); host summaries remain host evidence, not proofs or guest results.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns publication before deletion and honest execution claims. The current [result reader](../../scripts/results-records.py) and refresh orchestration own availability/extraction distinctions; this lesson adds no duplicate gate. LS repairs only its citations to resolving historical records. The live record refresh must retain previously published observations when raw is absent and must not label an absence-marker inspection as streaming the archive. This is an observed reporting defect, with no new compiler or guest run. [Review and retained check](../history/2026-10-10-lessons-register-and-cycle-followup.md).

## Notice it early

Before refreshing, compare the proposed analysis/CSV with the published record. If the new record says raw absent while the old one has member/line observations and a retirement note, preserve the observations and update availability separately. Check whether old lesson links still resolve and support their specific claim; a resolving numbered replacement can contain less evidence than the deleted file. [Actual old/new records](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a).

## Related lessons

[Publication before raw deletion](raw-retention-before-data-publication.md), [host-summary extraction](host-test-summary-extraction.md), [header recovery](headerless-result-tables.md), [capped member selection](extract-cap-hides-later-members.md), [shared index lost entries](shared-index-maintenance.md#shared-document-rewrite-lost-entries).

A concurrent archive of the [bitfield-array check](../history/data/v-bitfield-array-check-20261010.md) exposed the same missing-source ambiguity during supplemental extraction. The directory disappeared after inspection, and iterating its absent `stock/` path produced an empty output. A streamed read of the retained archive restored the actual baseline/current load records; missing input must remain unavailable rather than becoming zero outcomes. The generic published extract remained intact, and no raw was deleted by this repair. Source availability and nonempty expected records are specific to this observed reporting bug, not a new product admission gate.

A same-workstream inventory refresh overlapped retirement of the [LK slots archive](../history/data/lk-cpp-slots-20261005.tar.gz.md). Analysis and extracts were already pushed and deletion completed, but the refresh observed an absent path before the retirement update was committed; its missing-outside-DA status displaced the deletion record and freed-space credit. This review restores that observed retirement from the completed cleanup and published pre-deletion allocation. Inventory refresh and raw cleanup now finish sequentially in this continuation. Preserving saved observations also requires preserving the distinction between an observed deletion and an unexplained absent path; no raw was reconstructed or deleted again.

The [saved-read archive retirement](../history/data/v-saved-read-calls-20261009.tar.gz.md) repeats this inventory race: M2 removed it after all companion extracts were pushed at `582025441`; concurrent refresh `c7ca6e370` then replaced the selected row's retirement status with missing-outside-DA. The archive had already been read and its evidence remained intact. Publication `ae181b529` restores the observed retirement and allocation credit while retaining every extract link; no second deletion or reconstructed raw is claimed.
