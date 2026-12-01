# sc-callback-assembly-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-callback-assembly-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CALLBACK-ASSEMBLY-EFFECTS-20261012.md](../../archive/experiments/sc-static-calls/CALLBACK-ASSEMBLY-EFFECTS-20261012.md):

> Saved WK rows identify `delay_fn` and `delay_halt_fn`. The paired thirteen-body
> canonical query retains their three/two targets and all ordinary writers,
> but keeps both slots open. WK must measure the effect on their core readers;
> this supplies no APIC closure gain. LLVM/Clang 18.1.3, canonical assets in
> `/workspaces/canonical/20261006-2d3e88d9f/` read in place; no image batch or guest.
>
> Key CSV. Frozen sources, failures and
> checks: `results/sc-callback-assembly-20261012.tar.gz`.

Recorded command/input/tool observations:

- `sc-callback-assembly-20261012/bounded-static-controls/__SCK__nonnull_void-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-callback-assembly-20261012/accepted-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-callback-assembly-20261012/bounded-static-controls/null-lowered.bc -disable-output
- `sc-callback-assembly-20261012/bounded-static-controls/__SCK__null_open-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-callback-assembly-20261012/accepted-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-callback-assembly-20261012/bounded-static-controls/null-lowered.bc -disable-output
- `sc-callback-assembly-20261012/bounded-static-controls/__SCK__null_read-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-callback-assembly-20261012/accepted-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-callback-assembly-20261012/bounded-static-controls/null-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-callback-assembly-20261012/before-corrected-test.log`: AssertionError: ('module', {'btf_variable': 111, 'closed': True, 'encoded': True, 'object': 'callback_slot', 'prototype': 18, 'readers': ['slot_caller', 'slot_compare_choices', 'slot_compare_loop', 'slot_is_add'], 'readonly': False, 'targets': ['target_add', 'target_xor'], 'unknown': [], 'writers': ['store_slot']})
- `sc-callback-assembly-20261012/bounded-indirect-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-callback-assembly-20261012/bounded-indirect-controls/argument_escape_fixture-bindings.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=5
- `sc-callback-assembly-20261012/bounded-indirect-controls/argument_escape_fixture-bindings.json`: write_effects.unattributed_write_sites[0].reason=opaque_indirect_memory_effect
- `sc-callback-assembly-20261012/wk-status-readback.md`: | loop_bound: infinite loop detected at insn # | 199 | U |
- `sc-callback-assembly-20261012/wk-status-readback.md`: | pointer_provenance: # invalid mem access 'scalar' | 128 | V |
- `sc-callback-assembly-20261012/wk-status-readback.md`: U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T210138Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,912 regular files and read 676 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-callback-assembly-20261012/delivered/archive/experiments/sc-static-calls/callback-assembly-effects-20261012.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-callback-assembly-20261012.tar.gz.001.csv](sc-callback-assembly-20261012.tar.gz.001.csv), [sc-callback-assembly-20261012.tar.gz.002.csv](sc-callback-assembly-20261012.tar.gz.002.csv), [sc-callback-assembly-20261012.tar.gz.003.csv](sc-callback-assembly-20261012.tar.gz.003.csv), [sc-callback-assembly-20261012.tar.gz.004.csv](sc-callback-assembly-20261012.tar.gz.004.csv), [sc-callback-assembly-20261012.tar.gz.005.csv](sc-callback-assembly-20261012.tar.gz.005.csv), [sc-callback-assembly-20261012.tar.gz.006.csv](sc-callback-assembly-20261012.tar.gz.006.csv), [sc-callback-assembly-20261012.tar.gz.007.csv](sc-callback-assembly-20261012.tar.gz.007.csv), [sc-callback-assembly-20261012.tar.gz.008.csv](sc-callback-assembly-20261012.tar.gz.008.csv), [sc-callback-assembly-20261012.tar.gz.009.csv](sc-callback-assembly-20261012.tar.gz.009.csv), [sc-callback-assembly-20261012.tar.gz.010.csv](sc-callback-assembly-20261012.tar.gz.010.csv), [sc-callback-assembly-20261012.tar.gz.011.csv](sc-callback-assembly-20261012.tar.gz.011.csv), [sc-callback-assembly-20261012.tar.gz.012.csv](sc-callback-assembly-20261012.tar.gz.012.csv), [sc-callback-assembly-20261012.tar.gz.013.csv](sc-callback-assembly-20261012.tar.gz.013.csv), [sc-callback-assembly-20261012.tar.gz.014.csv](sc-callback-assembly-20261012.tar.gz.014.csv), [sc-callback-assembly-20261012.tar.gz.015.csv](sc-callback-assembly-20261012.tar.gz.015.csv), [sc-callback-assembly-20261012.tar.gz.016.csv](sc-callback-assembly-20261012.tar.gz.016.csv), [sc-callback-assembly-20261012.tar.gz.017.csv](sc-callback-assembly-20261012.tar.gz.017.csv), [sc-callback-assembly-20261012.tar.gz.018.csv](sc-callback-assembly-20261012.tar.gz.018.csv), [sc-callback-assembly-20261012.tar.gz.019.csv](sc-callback-assembly-20261012.tar.gz.019.csv), [sc-callback-assembly-20261012.tar.gz.020.csv](sc-callback-assembly-20261012.tar.gz.020.csv), [sc-callback-assembly-20261012.tar.gz.021.csv](sc-callback-assembly-20261012.tar.gz.021.csv), [sc-callback-assembly-20261012.tar.gz.022.csv](sc-callback-assembly-20261012.tar.gz.022.csv), [sc-callback-assembly-20261012.tar.gz.023.csv](sc-callback-assembly-20261012.tar.gz.023.csv), [sc-callback-assembly-20261012.tar.gz.024.csv](sc-callback-assembly-20261012.tar.gz.024.csv), [sc-callback-assembly-20261012.tar.gz.025.csv](sc-callback-assembly-20261012.tar.gz.025.csv), [sc-callback-assembly-20261012.tar.gz.026.csv](sc-callback-assembly-20261012.tar.gz.026.csv), [sc-callback-assembly-20261012.tar.gz.027.csv](sc-callback-assembly-20261012.tar.gz.027.csv), [sc-callback-assembly-20261012.tar.gz.028.csv](sc-callback-assembly-20261012.tar.gz.028.csv), [sc-callback-assembly-20261012.tar.gz.029.csv](sc-callback-assembly-20261012.tar.gz.029.csv), [sc-callback-assembly-20261012.tar.gz.030.csv](sc-callback-assembly-20261012.tar.gz.030.csv), [sc-callback-assembly-20261012.tar.gz.031.csv](sc-callback-assembly-20261012.tar.gz.031.csv), [sc-callback-assembly-20261012.tar.gz.032.csv](sc-callback-assembly-20261012.tar.gz.032.csv), [sc-callback-assembly-20261012.tar.gz.033.csv](sc-callback-assembly-20261012.tar.gz.033.csv).
