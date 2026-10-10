# p-byte-regions-20261009.tar.gz

Reviewed 2026-10-10 from `results/p-byte-regions-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained p byte regions 20261009 experiment output.

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Retained compiler preparation and source snapshot: the original assembly baseline records 27,324 inline sites, 27,292 decoded sites and one failure form. Four archived source-input tables retain unresolved schemas. This is historical compiler diagnostic evidence, not a new WK run or admission gain.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-byte-regions-20261009/baseline-mc.log` | `diagnostic` | P_ASM_IRQ_REGION	bpf_selem_unlink_nofail	2 |
| `p-byte-regions-20261009/baseline-mc.log` | `diagnostic` | P_MEMCPY_LOOP	trace_event_raw_event_bpf_xdp_link_attach_failed |
| `p-byte-regions-20261009/baseline-mc.log` | `diagnostic` | P_MEMCPY_LOOP	perf_trace_bpf_xdp_link_attach_failed |
| `p-byte-regions-20261009/baseline-mc.json` | `failure_forms\[0].asm` | .byte 0xf3,0x0f,0xa6,0xd0 |
| `p-byte-regions-20261009/baseline-mc.json` | `failure_forms\[0].constraints` | ={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags} |
| `p-byte-regions-20261009/baseline-mc.json` | `failure_forms\[0].first_function` | sha256_blocks_phe |


[Key extract](p-byte-regions-20261009.tar.gz.key.csv): 3,695 rows, 389,030 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 585 regular members; 46 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 4 extraction limitations. p-byte-regions-20261009/compiler-source/migrate/rules.tsv: column meanings unknown; row count includes the first positional record. p-byte-regions-20261009/compiler-source/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: column meanings unknown; row count includes the first positional record. p-byte-regions-20261009/compiler-source/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: column meanings unknown; row count includes the first positional record. Full limitation fields are in the CSV.

