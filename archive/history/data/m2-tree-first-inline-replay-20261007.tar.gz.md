# m2-tree-first-inline-replay-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-tree-first-inline-replay-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 tree first inline replay 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Historical source/section replay for inlined `rb_first_postorder`, not a new guest execution. The saved body and section tables have explicit headers. Their archived C++ writers establish the column meanings; the earlier reader misclassified those headers.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-tree-first-inline-replay-20261007/final-closure.tsv` | `counts.kind.definition` | 2 |
| `m2-tree-first-inline-replay-20261007/final-closure.tsv` | `counts.kind.direct` | 1 |
| `m2-tree-first-inline-replay-20261007/initial-failure/build-driver.log` | `diagnostic` | /workspaces/repository/experiments/v-verifier/tree_closure_driver.c:3:10: fatal error: 'types.h' file not found |


[Key extract](m2-tree-first-inline-replay-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. No structured/text member exceeds the original inspection bound. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Table recovery

[Named table extract](m2-tree-first-inline-replay-20261007.tar.gz.tables.csv) preserves every saved body/section cell and the archived writer's header coordinates. The [existing extract](m2-tree-first-inline-replay-20261007.tar.gz.key.csv) keeps earlier positional cells and interpretations under `prior_reader_*`; their counts included the header and are superseded by the named extract.

`instructions` counts surviving non-debug IR instructions attributed through inlining debug scopes; nested attributions may overlap. Section `identical` compares the writer's selected ELF header fields and section data. Both replay tables record unequal required `.BTF` and `.BTF.ext`, even though required executable sections, symbols and relocations compare equal. This is a failed complete required-section comparison, not a byte-identical rebuilt object, fresh admission or guest execution.

## Retention

Raw removed after this analysis and all linked CSVs were pushed (commit `e72e2217`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
