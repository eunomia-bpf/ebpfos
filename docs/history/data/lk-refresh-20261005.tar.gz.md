# lk-refresh-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-refresh-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 30,908,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Thirty-provider refresh (2026-10-05): STATUS.md, raw
> `results/lk-refresh-20261005/composed/`. R image #15 `edca1171…`, four-vCPU KVM:
> **29 active / 32 cumulative component programs**, 16 observers, **30 admitted
> functions**, **12 linked (3 global / 9 static)**, duplication **13/12 = 1.083**.
> **28 confirmed initially**; phases **28/28/27/29**, all twelve linked members
> every phase, entry calls 802/891/888/890. Output equal; zero fallbacks/import
> calls; stateless epoch replacement/stale refusal/rollback pass, zero importer
> reloads. Initial linked verification 54.064 ms, one noisy observation.

Recorded command/input/tool observations:

- `lk-refresh-20261005/initial/new-special_mapping_close/sections.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/section-entry/sections.so -passes=u-section-conventions,verify /workspaces/repository/.build/lk-component-linker/route/source.bc -o /workspaces/repository/.build/lk-component-linker/route/sections.bc
- `lk-refresh-20261005/initial/new-special-with-features/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-refresh-20261005/new-special_mapping_close/component.o
- `lk-refresh-20261005/initial/new-mm_free_global_asid/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-refresh-20261005/new-mm_free_global_asid/component.o

Observed results (source statements, including failed attempts):

- `lk-refresh-20261005/composed/console.log`: LK_COMPOSED phase=stale-rejected symbol=bprm_stack_limits calls=4 fallbacks=0 epoch=2 provider=73
- `lk-refresh-20261005/composed/console.log`: LK_SUBPROGRAM phase=stale-rejected entry=lk_bprm_stack_limits_entry member=bprm_stack_limits calls=4
- `lk-refresh-20261005/composed/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-refresh-20261005/composed/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `lk-refresh-20261005/composed/console.log`: stack depth 0+0+0+0+0
- `lk-refresh-20261005/baseline.json`: [11].admitted=true
- `lk-refresh-20261005/baseline.json`: [12].admitted=true
- `lk-refresh-20261005/baseline.json`: [13].admitted=true

The extract contains 15,449 observation/field/table rows from 115 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 467 regular files and read 418 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- lk-refresh-20261005/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-refresh-20261005/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read
- lk-refresh-20261005/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-refresh-20261005/feature-bits.tsv: 768 rows disagree with the table header
- lk-refresh-20261005/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [lk-refresh-20261005.tar.gz.001.csv](lk-refresh-20261005.tar.gz.001.csv), [lk-refresh-20261005.tar.gz.002.csv](lk-refresh-20261005.tar.gz.002.csv).
