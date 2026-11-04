# m2-dynptr-access-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-dynptr-access-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 dynptr access round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [DYNPTR-ACCESS.md](../../../experiments/m2-busybox-set/DYNPTR-ACCESS.md).

Saved source-recheck inventory output (`m2-dynptr-access-round-20261007/source-recheck/command-2.log`) is retained in the [key extract](m2-dynptr-access-round-20261007.tar.gz.key.csv); it is not an invocation or execution verdict.

The original source control covers `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`, `bpf_dynptr_adjust`, `bpf_dynptr_data`: 4 compiled, 4 admitted, 2048 cases and 0 recorded differences.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-dynptr-access-round-20261007/summary.json` | `confirmed_closure_complete` | 70 |
| `m2-dynptr-access-round-20261007/producer/summary.json` | `compiled` | 4 |
| `m2-dynptr-access-round-20261007/producer/summary.json` | `admitted` | 4 |
| `m2-dynptr-access-round-20261007/producer/summary.json` | `cases` | 2048 |
| `m2-dynptr-access-round-20261007/producer/summary.json` | `differences` | 0 |
| `m2-dynptr-access-round-20261007/summary.json` | `load_rejected` | 805 |

[Key extract](m2-dynptr-access-round-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 77 regular members; 60 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. The original large-JSON skips are resolved below. The full saved per-function table was also read for outcome distributions; no other non-JSON text member exceeds the original inspection bound. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Structured-member review

[Structured key data](m2-dynptr-access-round-20261007.tar.gz.structured.csv) retains the saved census, closure and milestone JSON fields after complete in-memory parses. Exact scalar fields and small lists retain JSON-pointer coordinates; larger dependency/name collections retain lengths and per-field aggregates. Row sums can overlap and are not distinct-function coverage. Full graph/witness lists are summarized. The full saved per-function table supplies named-column outcome distributions, preserving its historical cohort scope.

Saved barrier counts agree with the image denominator, qualified-name lists agree with their historical counts, and every candidate's complete-closure size is null. These are separate original snapshots, not new compilation, admission, execution or a new census. Existing key observations remain preserved.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `6b9dec84`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
