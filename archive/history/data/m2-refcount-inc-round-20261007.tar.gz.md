# m2-refcount-inc-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-refcount-inc-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 refcount inc round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [REFCOUNT-INC-REVIEW.md](../../../experiments/m2-busybox-set/REFCOUNT-INC-REVIEW.md).

Recorded invocation/tool observation (`m2-refcount-inc-round-20261007/producer/final/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `refcount_inc.3570`, `refcount_dec_if_one`. Its summary records 2 compiled, 2 admitted, 1024 cases, 0 differences. Recorded scope: private counter protocol only; ownership/destruction/concurrency unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-refcount-inc-round-20261007/summary.json` | `confirmed_closure_complete` | 85 |
| `m2-refcount-inc-round-20261007/refinc/summary.json` | `compiled` | 2 |
| `m2-refcount-inc-round-20261007/refinc/summary.json` | `admitted` | 2 |
| `m2-refcount-inc-round-20261007/refinc/summary.json` | `cases` | 1024 |
| `m2-refcount-inc-round-20261007/refinc/summary.json` | `differences` | 0 |
| `m2-refcount-inc-round-20261007/producer/final/summary.json` | `compiled` | 2 |


[Key extract](m2-refcount-inc-round-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Images, IR/BTF and objects were not copied. Original observations retain normalized source coordinates; new extracts use streamed source lines or JSON pointers.

## Saved-data review

Adjacent [structured CSV pages](INDEX.md) retain complete JSON parses as scalar fields, small lists and larger collection aggregates; named-table distributions; and selected diagnostic statements from full text streams. Paging removes the former cumulative cap. Graph/witness lists remain summarized and table sums may overlap; they do not establish distinct coverage or new admission. Repeated statements retain occurrence counts and first/last source coordinates. Original non-limitation observations remain in the key extract.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `363ff120`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
