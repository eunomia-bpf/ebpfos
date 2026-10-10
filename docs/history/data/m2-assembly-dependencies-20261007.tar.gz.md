# m2-assembly-dependencies-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-assembly-dependencies-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 assembly dependencies 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [ASSEMBLY-CALLS.md](../../../experiments/m2-busybox-set/ASSEMBLY-CALLS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-assembly-dependencies-20261007/canonical.json` | `count` | 1012 |
| `m2-assembly-dependencies-20261007/ASSEMBLY-CALLS.md` | `diagnostic` | **2150 inline sites in 1515 functions expose 11 named control-transfer dependencies.** These are additional static obligations, not admitted calls or exact dynamic closures. |
| `m2-assembly-dependencies-20261007/ASSEMBLY-CALLS.md` | `diagnostic` | Its transfer records and parser/data flags are retained in the raw report. They are not attributed to individual IR entries or omitted from a claimed complete decoded closure. No new KVM or switching result is claimed. |
| `m2-assembly-dependencies-20261007/fixture-controls.log` | `diagnostic` | 16 inline cases + module call, unknown/partial/data controls, deterministic output and unchanged input: pass |
| `m2-assembly-dependencies-20261007/assembly-calls-summary.json` | `module_assembly.instruction_count` | 281 |

[Key extract](m2-assembly-dependencies-20261007.tar.gz.key.csv): 320 rows, 36,329 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 16 regular members; 9 selected text observations. Images, IR/BTF and objects were not copied. Original inspection skipped the 14,698,532-byte assembly JSON under its then-current text bound; that member has now been fully parsed in memory. Other recorded scope remains unchanged. Line coordinates refer to the inspected text after ANSI removal and CR-to-newline normalization, not raw byte positions.

## Retention

Raw retained for linked historical reports. Full JSON aggregation agrees with the saved summary: 32,837 inline sites in 7,566 functions; 2,150 sites in 1,515 functions contain calls. Parser failures affect 16,745 sites and unexpanded templates 21,887; these categories overlap. Exact transfer and flag distributions are extracted. `measurement_only=true`: no new compiler, verifier, KVM or closure-complete result is claimed.

