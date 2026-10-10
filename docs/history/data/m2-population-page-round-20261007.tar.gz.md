# m2-population-page-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-population-page-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 population page round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [POPULATION-PAGE-CLOSURES.md](../../../experiments/m2-busybox-set/POPULATION-PAGE-CLOSURES.md).

Recorded invocation/tool observation (`m2-population-page-round-20261007/population/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The private unreserved-chunk accounting control records 4 admitted functions, 1,024 cases and zero differences; allocation, page population and shared synchronization remain unproven. The separate `copy_page` control records 1,024 matching paired cases. The 80 closed-root count is historical.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-population-page-round-20261007/summary.json` | `confirmed_closure_complete` | 80 |
| `m2-population-page-round-20261007/page/summary.json` | `differences` | 0 |
| `m2-population-page-round-20261007/population/summary.json` | `compiled` | 4 |
| `m2-population-page-round-20261007/population/summary.json` | `admitted` | 4 |
| `m2-population-page-round-20261007/population/summary.json` | `cases` | 1024 |
| `m2-population-page-round-20261007/population/summary.json` | `differences` | 0 |


[Key extract](m2-population-page-round-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Images, IR/BTF and objects were not copied. Original observations retain normalized source coordinates; new extracts use streamed source lines or JSON pointers.

## Saved-data review

Adjacent [structured CSV pages](INDEX.md) retain complete JSON parses as scalar fields, small lists and larger collection aggregates; named-table distributions; and selected diagnostic statements from full text streams. Paging removes the former cumulative cap. Graph/witness lists remain summarized and table sums may overlap; they do not establish distinct coverage or new admission. Repeated statements retain occurrence counts and first/last source coordinates. Original non-limitation observations remain in the key extract.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `f87e8b9b`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
