# A case extract omitted literal setup fields

When setup and case records share a CSV, the schema must represent both. A completed guest can otherwise be followed by a failed host writer, leaving the execution result captured but its published extract incomplete.

## What happened

The October 14 [mount propagation report](../experiments/proto/archive/loops/mount-busy-verified-steps/analysis.md) fails after both KVM guests pass because it assumes identical generated latch labels. Existing bitmap-bound preparation changes one inlining suffix from native `.i3` to compiled `.i4`; the actual phase and header correspond, and every measured edge/read sequence matches. The repaired boundary table preserves native and compiled latch columns separately and rechecks the captured outputs. The failed extractor and assertion remain under `results/proto-mount-busy-20261014-01/`; no executable or guest changes. A generated-name representation mismatch is a host reporting failure, not a differential execution failure.

The 2026-10-10 [negation producer commit](https://github.com/eunomia-bpf/ebpfos/commit/3e9f224af) and [completed-run analysis](../history/data/px3-negation-complement-carry-20261010-02.md) preserve this post-execution failure.

The [completed negation run](../history/data/px3-negation-complement-carry-20261010-02.md) passed native KVM checks, then its host CSV writer raised `ValueError` because its field list omitted the setup record's `forms`, `widths`, `modes` and `trials`. The retained extraction notice and original runner identify the failure. Corrected schema re-extracted the same archive without another guest.

The October 13 [latched-tree compiler prototype](../experiments/proto/archive/loops/bpf-ksym-verified-steps/analysis.md)
repeats this record-boundary mismatch while reading an oracle stream. Each
row contains an explicit event count, its three-cell events, then four writer
control cells. The first report treated the suffix as more events and failed
its count assertion after both KVM guests had completed successfully.
Restrict the event slice to the recorded count and independently check the
control suffix. The original extractor, assertion and repaired report remain
under `results/proto-bpf-ksym-20261013-02/`; 5,184 compiled comparisons are
re-extracted from the same outputs without another guest. A report assertion
is not a native execution mismatch or a verifier rejection.

## Root cause

On 2026-10-11 the assembly verdict reader repeated this schema mismatch in
the input direction: it required the historical `kind` column even though
its own current CSV emits body rows without that column. Comparing retained
WK `222602` with `wk-assembly-222602.csv` raised `KeyError: 'kind'` before
writing output. The reader now accepts both formats and still filters
non-body records in the historical mixed table. The [analysis and four-row
CSV](../../experiments/p-asm-files/BATCH.md) retain the failed read and repaired
120-name comparison; the host control exercises real named gains/losses and
excludes alias/total admissions. No new KVM run or compiler gain is claimed.

The field list covered case records but omitted literal setup fields. The writer's rejection is evidence of a representation mismatch after execution, not a native comparison failure. Raw `results/px3-negation-complement-carry-20261010-02/` retains the extraction notice, runner and same original archive, as documented in [the analysis](../history/data/px3-negation-complement-carry-20261010-02.md).

## Options and trade-offs

Adding explicit setup columns preserves the records in one table with empty nonapplicable cells. Separate typed tables could avoid sparse columns but need more joins and publication effort. Silently discarding extra fields loses the setup needed to interpret the cases. Re-extracting intact captured records is cheaper than another KVM run and preserves the original measurement; it cannot recover bytes absent from raw. These are Python report choices, not product compiler or Linux-semantic changes. Stock acceptance and runtime speed are unmeasured here; complete evidence fits [Design Measurement](../../docs/design.md).

## Decision and rule location

The schema repair lives in [the native prototype's extraction](../../experiments/proto/archive/native-abi/negation-complement-carry/analysis.md); [CONTRIBUTING.md](../../CONTRIBUTING.md) owns committed analyses and small key CSVs. The original guest verdict and host writer exception remain separately identified. No second guest is claimed.

## Notice it early

Feed a real setup record and a real case record through the same writer before publishing. Check named fields and final row counts, and distinguish a post-guest extraction exception from a guest failure or actual missing suffix.

## Related lessons

[Missing printk suffixes](printk-record-limit-truncates-case-fields.md), [explicit table schemas](headerless-result-tables.md), [obsolete macro bodies](macro-edit-retained-obsolete-body.md), [serial interleaving](interleaved-serial-records.md).


The [October18 scheduler source-intake/CSVs](../experiments/p-asm-files/source-prototypes-20261018/analysis.md) completes native/compiled named-service guests,but the common CSV collector rejects RT catalog outcomes containing the new `candidate` field. Retain the union of actual fields after the standard columns and replay the same receipts;do not discard the field or rerun guests to repair a writer. The pre-fix host replay retains the ValueError,the corrected tables retain candidate incarnations,and the real five-entry cohort round-trips them in the regression test. All25 byte checks and six equal workload windows survive;zero attached-counter hits still gives no individual execution claim.

The [October28 V composition readback and CSVs](../../experiments/v-linking/composition-20261028/analysis.md) repeat this after three controllers complete 272, 272 and 304 checks with module unload. The host reader mistakenly requires the observation phase last_close_keeps_b in the separate check-name column. Validate phase names against the observations table, and recheck the same complete real KVM exports without rerunning them or assigning new execution credit. A first host-only audit uses system Python without pytest; the existing test venv completes all three corrected readers. The fourth original guest has a separate bpffs cleanup assertion failure and requires its own fresh rerun.
