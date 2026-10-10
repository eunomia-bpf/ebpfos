# m2-module-store-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-module-store-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 module store round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [MODULE-STORE-REVIEW.md](../../../experiments/m2-busybox-set/MODULE-STORE-REVIEW.md).

Recorded invocation/tool observation (`m2-module-store-round-20261007/new-lifted-census.log`):

0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/m2-module-store-review/census.so -passes=ebpfos-idiom-census -disable-output /workspaces/repository/results/m2-module-store-round-20261007/p-asm-module-helper-immediate-20261007/lifted.bc

The original recorded control covers `int3_selftest_callee`. Its summary records 1024 paired cases, 0 differences. Recorded scope: private 32-byte stack buffer for the plain module-assembly helper; INT3 exception caller unmeasured.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-module-store-round-20261007/summary.json` | `confirmed_closure_complete` | 86 |
| `m2-module-store-round-20261007/p-asm-module-store-20261007/summary.json` | `differences` | 0 |
| `m2-module-store-round-20261007/summary.json` | `load_rejected` | 805 |
| `m2-module-store-round-20261007/summary.json` | `configured_first_structural_barrier.closed_direct_graph_admitted` | 86 |
| `m2-module-store-round-20261007/summary.json` | `rejected_fixture_contexts` | 23 |
| `m2-module-store-round-20261007/summary.json` | `compiler_fixture_paired_cases` | 2048 |


[Key extract](m2-module-store-round-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Images, IR/BTF and objects were not copied. The original extract retains its normalized source coordinates; the new extract uses streamed source-line or JSON-pointer coordinates.

## Saved-data review

[m2-module-store-round-20261007.tar.gz.structured.001.csv](m2-module-store-round-20261007.tar.gz.structured.001.csv), [m2-module-store-round-20261007.tar.gz.structured.002.csv](m2-module-store-round-20261007.tar.gz.structured.002.csv), [m2-module-store-round-20261007.tar.gz.structured.003.csv](m2-module-store-round-20261007.tar.gz.structured.003.csv), [m2-module-store-round-20261007.tar.gz.structured.004.csv](m2-module-store-round-20261007.tar.gz.structured.004.csv) retain completely parsed JSON scalars and small lists, larger collection lengths and per-field aggregates, named-table distributions and selected diagnostic statements from full text streams. The former cumulative extraction cap is removed through adjacent CSV pages. Large graph/witness lists remain summarized, and table row sums may overlap; they do not establish distinct coverage or new admission. Repeated log statements retain occurrence counts and first/last source-line coordinates. Earlier non-limitation observations remain in the original key extract.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `25548d58`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
