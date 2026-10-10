# p-mc-core-diagnostics-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-mc-core-diagnostics-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p mc core diagnostics 20261008 experiment output.
Original experiment context: [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-mc-core-diagnostics-20261008/whole.log` | `diagnostic` | P_ASM_IRQ_REGION	bpf_selem_unlink_nofail	2 |
| `p-mc-core-diagnostics-20261008/whole.log` | `diagnostic` | P_MC_FAILURE {"asm":"movq %gs:$1, $0","constraints":"=r,*m,~{dirflag},~{fpsr},~{flags}","function":"perf_trace_initcall_start","reason":"segmented memory needs a typed machine context"} |
| `p-mc-core-diagnostics-20261008/whole.log` | `diagnostic` | P_MC_FAILURE {"asm":"movq %gs:$1, $0","constraints":"=r,*m,~{dirflag},~{fpsr},~{flags}","function":"perf_trace_initcall_level","reason":"segmented memory needs a typed machine context"} |
| `p-mc-core-diagnostics-20261008/whole.log` | `diagnostic` | P_MC_FAILURE {"asm":"movq %gs:$1, $0","constraints":"=r,*m,~{dirflag},~{fpsr},~{flags}","function":"perf_trace_initcall_finish","reason":"segmented memory needs a typed machine context"} |
| `p-mc-core-diagnostics-20261008/whole.log` | `diagnostic` | P_MC_FAILURE {"asm":"cli","constraints":"~{memory},~{dirflag},~{fpsr},~{flags}","function":"start_kernel","reason":"effect instruction requires its lowering: CLI"} |
| `p-mc-core-diagnostics-20261008/whole.log` | `diagnostic` | P_MC_FAILURE {"asm":"sti","constraints":"~{memory},~{dirflag},~{fpsr},~{flags}","function":"start_kernel","reason":"effect instruction requires its lowering: STI"} |


[Key extract](p-mc-core-diagnostics-20261008.tar.gz.key.csv): 2,825 rows, 900,986 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 540 regular members; 27 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 5 extraction limitations. Key extract exceeded 900,000 bytes; raw retained. p-mc-core-diagnostics-20261008/compiler-source/componentizer/migrate/rules.tsv: column meanings unknown; row count includes the first positional record. p-mc-core-diagnostics-20261008/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: column meanings unknown; row count includes the first positional record. Full limitation fields are in the CSV.

