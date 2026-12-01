# lk-address-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-address-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 8,388,608 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Address-entry step (2026-10-05): STATUS.md, raw
> `results/lk-address-20261005/r-composed-wide/`. **27 active / 30 cumulative
> component programs**, 16 observers, **28 admitted sources**, **12 linked
> (three global / nine static)**, duplication **13/12 = 1.083**, **27 confirmed
> executing initially**; phases 27/26/25/26, all twelve linked members every phase.
> Equal output, zero fallbacks/source-native imports; selected verification
> **40.914 ms**, one observation. Same R image `4deace95…`, no kernel rebuild.

Recorded command/input/tool observations:

- `lk-address-20261005/struct-file/linked/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/retry.bc -o /workspaces/repository/results/lk-address-20261005/struct-file/linked/component.o
- `lk-address-20261005/cut-copy_from_kernel_nofault_allowed/linked/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/retry.bc -o /workspaces/repository/results/lk-address-20261005/cut-copy_from_kernel_nofault_allowed/linked/component.o
- `lk-address-20261005/struct-timespec64/linked/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/retry.bc -o /workspaces/repository/results/lk-address-20261005/struct-timespec64/linked/component.o

Observed results (source statements, including failed attempts):

- `lk-address-20261005/r-composed/console.log`: LK_COMPOSED phase=stale-rejected symbol=bprm_stack_limits calls=4 fallbacks=0 epoch=2 provider=67
- `lk-address-20261005/r-composed/console.log`: LK_SUBPROGRAM phase=stale-rejected entry=lk_bprm_stack_limits_entry member=bprm_stack_limits calls=4
- `lk-address-20261005/r-composed/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-address-20261005/r-composed/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `lk-address-20261005/r-composed/console.log`: stack depth 0+0+0+0+0
- `lk-address-20261005/wider-driver.log`: {"id": "struct:file", "build_rc": 0, "linked_admitted": 1, "admission_rounds": [{"pass": false, "programs": 0, "members": 0, "verification_us": 436, "driver_rc": 1}, {"pass": true, "programs": 1, "members": 1, "verification_us": 612, "driver_rc": 0}]}
- `lk-address-20261005/wider-driver.log`: {"id": "struct:timespec64", "build_rc": 0, "linked_admitted": 1, "admission_rounds": [{"pass": false, "programs": 0, "members": 0, "verification_us": 575, "driver_rc": 1}, {"pass": true, "programs": 1, "members": 1, "verification_us": 1179, "driver_rc": 0}]}
- `lk-address-20261005/wider-driver.log`: {"cohort_functions": 1031, "entry_ready": 144, "entry_unavailable": 887, "planned_groups": 108, "measured_groups": 3, "measured_source_functions": 3, "members_in_codegen_complete_objects": 3, "paired_individual_admitted": 3, "linked_admitted": 3, "baseline_programs_in_admitted_objects": 3, "linked_programs_in_admitted_objects": 3, "admitted_global_members": 0, "admitted_static_members": 3, "baseline_verification_us_all_attempts": 2031, "linked_verification_us_all_attempts": 3514, "linked_verification_us_admitted_objects": 2273, "call_cost_ns": null, "composed_count": null, "limit": "incremental admission only; failed-object transien

The extract contains 10,720 observation/field/table rows from 42 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 174 regular files and read 146 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-address-20261005.tar.gz.001.csv](lk-address-20261005.tar.gz.001.csv).
