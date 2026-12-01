# A call-binding report counted unknown writes but omitted their source sites

A report can preserve an aggregate unresolved-write count while omitting the individual stores, reasons and NULL possibility needed to find the actual call-binding barrier. Cached reports are useful only if publication retains the analysis facts needed by the next compiler repair.

## What happened

On 2026-10-10 [7188b6d4](https://github.com/eunomia-bpf/ebpfos/commit/7188b6d4) records WK `035509` retaining static and field binding reports, but the field publication contains only counts for 19,377 unassociated writes. APIC and clock targets remain open; counts alone cannot identify the writers. The C++ pass now publishes its existing unassociated rows, field unknown reasons and NULL possibility. [The analysis](../archive/experiments/sc-static-calls/write-sites.md), [three-control CSV](../archive/experiments/sc-static-calls/field-write-sites-20261010.csv) and [WK count extract](../archive/experiments/sc-static-calls/field-write-sites-WK-20261010.csv) retain the scope.

Three existing host compiler controls reproduce discovery's exact write rows (0/2/1), reproduce reason counts and emit byte-identical IR with reporting enabled or disabled. Raw `results/sc-field-write-sites-20261010.tar.gz` retains frozen source, IR/BTF/reports, commands and the initial assertion failure. No target-set or dispatch decision changes, no KVM control runs and no admission gain is measured. This workstream did not rerun those checks.

## Root cause

Publication reduced existing analysis rows to aggregate counts. The information was available in the compiler, but the report boundary discarded it. This is distinct from failing to request or cache the reports: even a correctly restored report can omit the source evidence required to explain an unresolved target set.

## Options and trade-offs

Counts are compact but cannot locate a writer. Reanalyzing older IR costs work and may describe a different preparation. Publishing the existing rows adds bounded host output and reporting effort without changing Linux semantics, stock acceptance or runtime performance. Dumping unrelated full IR increases storage and review effort without necessarily answering the binding question. The selected C++ report change fits [Design P2/P9/Measurement](../../docs/design.md); a reported candidate store is not a closed target set, permission or admission verdict.

## Decision and rule location

[Field binding publication](../../tools/componentizer/indirect_calls/lower.h) retains the existing discovery evidence. [Design mutable call bindings](../../docs/design.md) owns closed verified target sets; [Implementation](../../docs/implementation.md) owns cause-first repairs. No new product authority or admission condition was added.

## Notice it early

Compare discovery rows with the published report, including unassociated stores, unknown reasons and possible NULL. Check that reporting preserves emitted IR. Before proposing a target-set repair, locate the actual writers behind the aggregate count and keep later unresolved barriers visible.

The [protected-CALL control/CSV](../archive/experiments/sc-static-calls/PROTECTED-CALL-EFFECTS-20261012.md)
initially requested registration rows with `recordFlows=false`, so the rows
were absent by construction. The corrected control enables reporting and
reads `probe_registration_sites`; its failed check and correction remain in
`results/sc-protected-call-effects-20261012T052111Z.tar.gz`. Reporting mode is
separate from effect discovery and must be enabled when checking published rows.

The [update-key field recurrence/CSV](../archive/experiments/sc-static-calls/UPDATE-KEY-FIELDS-20261012.md)
finds four APIC-blocking updates with the same `key_memory_flow` reason but
two different native storage fields. The existing key walk now records those
field identities even in compact reporting mode. The three-body pair preserves
all key sets, reasons and printed instruction IR; field identity supplies no
finite value domain or write authority. Raw:
`results/sc-update-key-fields-20261012T065532Z.tar.gz`.

## Related lessons

[Cached binding reports](cached-source-binding-reports.md), [static-call bindings](static-call-bindings.md), [cause-first clustering](failure-cause-clustering.md), [source census authority](source-census-authority.md).

## Producer statements and publication order

WK `110731` retains uncertain writer sites but drops the initializer/store/copy
statements behind each nominal field. The scoped [producer-site follow-up](../archive/experiments/sc-static-calls/PRODUCER-SITES-20261010.md)
therefore freezes those statements before lowering mutates or erases their values.
Three existing controls retain 28 producer rows without changing target-set or
representation decisions. Raw `results/sc-producer-sites-20261010.tar.gz` retains
`checks.json`, reports, commands and the original failed comparison.

The distinct [dispatcher-order trap](dispatcher-publication-order-used-host-addresses.md)
records the failed byte comparison and stable publication repair. The host
helper's [metadata mutation API trap](llvm-metadata-operands-are-not-mutable-range.md)
has its own failure and alternatives. Neither repair closes the source target
sets or grants admission credit; the report above remains discovery evidence.
