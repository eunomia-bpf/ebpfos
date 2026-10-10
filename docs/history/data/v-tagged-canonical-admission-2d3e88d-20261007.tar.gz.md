# v-tagged-canonical-admission-2d3e88d-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-tagged-canonical-admission-2d3e88d-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v tagged canonical admission 2d3e88d 20261007 experiment output.

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-tagged-canonical-admission-2d3e88d-20261007/canonical.json` | `count` | 1012 |
| `v-tagged-canonical-admission-2d3e88d-20261007/stock-verifier.log` | `diagnostic` | processed 317 insns (limit 1000000) max_states_per_insn 3 total_states 28 peak_states 28 mark_read 0 |
| `v-tagged-canonical-admission-2d3e88d-20261007/payload-sha256.json` | `identity-mismatch.json` | 385b80122a2783916d201f20e8b2ec93e478e5ae05ee7a559d32f840e53ca1d8 |
| `v-tagged-canonical-admission-2d3e88d-20261007/payload-sha256.json` | `join-failure.log` | 3f5923991d6807d76caf74554b7407e76ef237525c2aab9518df256775ee8c7c |
| `v-tagged-canonical-admission-2d3e88d-20261007/identity-mismatch.json` | `checker_failure` | ValueError: source evidence does not match canonical vmlinux |
| `v-tagged-canonical-admission-2d3e88d-20261007/type-closure-outcomes.json` | `results\[0].compiled_source_functions\[0]` | is_mergeable_anon_vma |


[Key extract](v-tagged-canonical-admission-2d3e88d-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 18 regular members; 12 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8bc235a3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
