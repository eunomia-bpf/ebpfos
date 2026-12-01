# lk-prepared-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-prepared-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 483,328 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Historical prepared-unit integration (2026-10-05): STATUS.md, raw
> `results/lk-prepared-20261005/`; link interface.
> Four-vCPU KVM on frozen #15 `edca1171…`: **29 active / 32 cumulative component
> loads**, 18 observers, **30 admitted / 28 initially confirmed**; phase counts
> 28/29/27/28. **14 linked (3 global / 11 static)**, duplication **15/14 = 1.071**.
> Equal output, zero native imports/fallbacks, epoch tests pass without importer
> reload. Initial linked verification 26.920 ms; no fresh timing or R count gain.

Recorded command/input/tool observations:

- `lk-prepared-20261005/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/prepared/described.bc -o /workspaces/repository/results/lk-prepared-20261005/package/component.o

Observed results (source statements, including failed attempts):

- `lk-prepared-20261005/composed/console.log`: LK_COMPOSED phase=stale-rejected symbol=bprm_stack_limits calls=4 fallbacks=0 epoch=2 provider=75
- `lk-prepared-20261005/composed/console.log`: LK_SUBPROGRAM phase=stale-rejected entry=lk_bprm_stack_limits_entry member=bprm_stack_limits calls=4
- `lk-prepared-20261005/units.tsv`: rows=3
- `lk-prepared-20261005/composed/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-prepared-20261005/composed/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `lk-prepared-20261005/finish-driver.log`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/results/lk-refresh-20261005/package-1/component-contract.json'
- `lk-prepared-20261005/restored-calls.tsv`: rows=2
- `lk-prepared-20261005/entries-selected.tsv`: rows=2

The extract contains 2,013 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 36 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-prepared-20261005.tar.gz.001.csv](lk-prepared-20261005.tar.gz.001.csv).
