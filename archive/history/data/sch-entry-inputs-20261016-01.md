# sch-entry-inputs-20261016-01

Recorded 2026-10-10 from `results/sch-entry-inputs-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sch entry inputs 20261016 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sch-entry-inputs-20261016-01/audit/free_rootdomain.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":3,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"free_rootdomain","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":3,"native_direct_calls":3,"unresolved_calls":0},{"arguments":1,"checked_loop_branches":0,"function":"__wk_load_component","helper_calls":0,"internal_callees":["free_rootdomain"],"internal_direct_calls":1,"machine_calls":0,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `sch-entry-inputs-20261016-01/audit/sched_post_fork.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":0,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"sched_post_fork","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":0,"native_direct_calls":0,"unresolved_calls":0},{"arguments":1,"checked_loop_branches":0,"function":"__wk_load_component","helper_calls":0,"internal_callees":["sched_post_fork"],"internal_direct_calls":1,"machine_calls":0,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `sch-entry-inputs-20261016-01/fresh/3969/native-boundary.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-entry-inputs-20261016-01/tools/native-fixed.so", "-passes=ebpfos-native-set,globaldce,verify", "/workspaces/repository/.build/sch-entry-inputs-20261016-01/fresh/3969/image.bc", "-o", "/workspaces/repository/.build/sch-entry-inputs-20261016-01/fresh/3969/unit.bc"], "rc": 0}
- `sch-entry-inputs-20261016-01/fresh/3969/component/storage-3969.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-entry-inputs-20261016-01/tools/wk-storage.so", "-passes=ebpfos-native-kernel-globals,globaldce,verify", "/workspaces/repository/.build/sch-entry-inputs-20261016-01/fresh/3969/3969.bc", "-o", "/workspaces/repository/.build/sch-entry-inputs-20261016-01/fresh/3969/component/bound-units/3969.bc"], "rc": 0}
- `sch-entry-inputs-20261016-01/fresh/3965/native-boundary.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-entry-inputs-20261016-01/tools/native-fixed.so", "-passes=ebpfos-native-set,globaldce,verify", "/workspaces/repository/.build/sch-entry-inputs-20261016-01/fresh/3965/image.bc", "-o", "/workspaces/repository/.build/sch-entry-inputs-20261016-01/fresh/3965/unit.bc"], "rc": 0}
- `sch-entry-inputs-20261016-01/audit-controls/argument_order.json`: dependency_failures[0].function=caller
- `sch-entry-inputs-20261016-01/audit-controls/argument_order.json`: dependency_failures[0].reason=compiled_call_abi
- `sch-entry-inputs-20261016-01/audit-controls/argument_order.json`: dependency_failures[0].status=physical_prototype

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 512 regular files and read 450 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sch-entry-inputs-20261016-01.001.csv](sch-entry-inputs-20261016-01.001.csv).
