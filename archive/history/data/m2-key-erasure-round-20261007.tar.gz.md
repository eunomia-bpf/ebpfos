# m2-key-erasure-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-key-erasure-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 key erasure round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [KEY-ERASURE-CLOSURE.md](../../../experiments/m2-busybox-set/KEY-ERASURE-CLOSURE.md).

Recorded invocation/tool observation (`m2-key-erasure-round-20261007/keyerasure/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original source control covers `crng_fast_key_erasure`, `chacha_block_generic`, `chacha_permute`: 3 compiled, 3 admitted, 1024 cases and 0 recorded differences. Recorded scope: private key rotation and output/state writes, including state-alias output; RNG locking/entropy/ownership unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-key-erasure-round-20261007/summary.json` | `confirmed_closure_complete` | 84 |
| `m2-key-erasure-round-20261007/keyerasure/summary.json` | `compiled` | 3 |
| `m2-key-erasure-round-20261007/keyerasure/summary.json` | `admitted` | 3 |
| `m2-key-erasure-round-20261007/keyerasure/summary.json` | `cases` | 1024 |
| `m2-key-erasure-round-20261007/keyerasure/summary.json` | `differences` | 0 |
| `m2-key-erasure-round-20261007/summary.json` | `load_rejected` | 805 |

[Key extract](m2-key-erasure-round-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Images, IR/BTF and objects were not copied. Original observations retain normalized source coordinates; new extracts use streamed source lines or JSON pointers.

## Saved-data review

Adjacent [structured CSV pages](INDEX.md) retain complete JSON parses as scalar fields, small lists and larger collection aggregates; named-table distributions; and selected diagnostic statements from full text streams. Paging removes the former cumulative cap. Graph/witness lists remain summarized and table sums may overlap; they do not establish distinct coverage or new admission. Repeated statements retain occurrence counts and first/last source coordinates. Original non-limitation observations remain in the key extract.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `572ad81d`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
