# lk-sections-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-sections-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 5,840,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Section-selected linked-entry step (2026-10-05): STATUS.md, raw
> `results/lk-sections-20261005/`. **26 active / 29 cumulative component
> programs**, 13 observer loads, **27 admitted sources** (nine linked,
> **three global / six static**), **25 confirmed executing initially**;
> phase counts 25/25/24/26, all nine linked sources in every phase. Equal output,
> zero fallback/source-native imports; selected initial verification **22.557 ms**;
> duplication **10/9 = 1.111**. Same R image `4deace95…`; no kernel rebuild.

Recorded command/input/tool observations:

- `lk-sections-20261005/cut-copy_from_kernel_nofault_allowed/linked/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/retry.bc -o /workspaces/repository/results/lk-sections-20261005/cut-copy_from_kernel_nofault_allowed/linked/component.o
- `lk-sections-20261005/cut-fault_in_kernel_space/linked/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-sections-20261005/cut-fault_in_kernel_space/linked/component.o

Observed results (source statements, including failed attempts):

- `lk-sections-20261005/r-composed/console.log`: LK_COMPOSED phase=stale-rejected symbol=bprm_stack_limits calls=4 fallbacks=0 epoch=2 provider=64
- `lk-sections-20261005/r-composed/console.log`: LK_SUBPROGRAM phase=stale-rejected entry=lk_bprm_stack_limits_entry member=bprm_stack_limits calls=4
- `lk-sections-20261005/r-composed/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-sections-20261005/r-composed/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `lk-sections-20261005/r-composed/console.log`: stack depth 0+0+0+0+0
- `lk-sections-20261005/summary.json`: admitted_static_members=0
- `lk-sections-20261005/summary.json`: linked_verification_us_admitted_objects=282
- `lk-sections-20261005/summary.json`: composed_count=null

The extract contains 9,118 observation/field/table rows from 23 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 110 regular files and read 92 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-sections-20261005.tar.gz.001.csv](lk-sections-20261005.tar.gz.001.csv).
