# sch-storage-identities-20261016-05

Recorded 2026-10-10 from `results/sch-storage-identities-20261016-05`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/boundary-providers-20261016/analysis.md](../../archive/experiments/sch-file-link/boundary-providers-20261016/analysis.md):

> Raw commands, retained inputs, intermediate IR, provider imports, entry refusals,
> complete serial/loader/verifier output and collected data are under
> `results/sch-boundary-joins-20261016-06/`. The unchanged execution image is
> `results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8 build6,
> LLVM18.1.3/BPFv4,7369 registered original IDs, vmlinux SHA256
> `20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
> Its historical2048-subprogram cap is not pristine upstream256. The frozen
> compiler/source/header bundle is the pushed callback-identity archive
> `results/sch-storage-identities-20261016-05/compiler.zip`; no live concurrent
> compiler files enter this check. The runtime/controller is restored from the
> retained `results/sch-cpu-nulls-20261016-01/orchestration.zip`. No separate
> native-oracle rerun or comparison with the different RT281 image is claimed.

Recorded command/input/tool observations:

- `sch-storage-identities-20261016-05/after/3893/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-storage-identities-20261016-05/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-storage-identities-20261016-05/after/3893/image.bc -o /workspaces/repository/.build/sch-storage-identities-20261016-05/after/3893/unit.bc
- `sch-storage-identities-20261016-05/after/3753/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-storage-identities-20261016-05/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-storage-identities-20261016-05/after/3753/image.bc -o /workspaces/repository/.build/sch-storage-identities-20261016-05/after/3753/unit.bc
- `sch-storage-identities-20261016-05/after/3827/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-storage-identities-20261016-05/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-storage-identities-20261016-05/after/3827/image.bc -o /workspaces/repository/.build/sch-storage-identities-20261016-05/after/3827/unit.bc

Observed results (source statements, including failed attempts):

- `sch-storage-identities-20261016-05/image-controls-run.json.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":0,"functions":[{"arguments":0,"checked_loop_branches":1,"function":"candidate","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `sch-storage-identities-20261016-05/image-controls-run.json.gz`: {"binding_failures":[{"compiled_id":0,"function":"candidate","image_id":0,"symbol":""}],"dependency_failures":[],"descriptor_calls":1,"functions":[{"arguments":0,"checked_loop_branches":0,"function":"candidate","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `sch-storage-identities-20261016-05/inspect-class.log.gz`: arg 2 name=error type=57973 kind=1
- `sch-storage-identities-20261016-05/source-members.json.gz`: [0].status=retained
- `sch-storage-identities-20261016-05/source-members.json.gz`: [1].status=retained
- `sch-storage-identities-20261016-05/body/3964/component/null-uses-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-storage-identities-20261016-05/null-after.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/sch-storage-identities-20261016-05/body/3964/component/component-percpu-bounds-0.bc", "-o", "/workspaces/repository/.build/sch-storage-identities-20261016-05/body/3964/component/component-null-uses-0.bc"], "rc": 0}
- `sch-storage-identities-20261016-05/body/3964/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[{"callee":"__ebpfos_checked_status_p4965","function":"do_sched_yield","reason":"native_dispatch_target_set","status":"runtime_targets_unestablished"}],"descriptor_calls":13,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"__ebpfos_native_member__raw_spin_lock","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":0,"native_direct_calls":1,"unresolved_calls":0},{"arguments":1,"checked_loop_branches":0,"function":"__ebpfos_native_member__raw_spin_unlock","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":0,"native_di
- `sch-storage-identities-20261016-05/body/3964/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-storage-identities-20261016-05/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-storage-identities-20261016-05/body/3964/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-storage-identities-20261016-05/body/3964/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 848 regular files and read 750 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-storage-identities-20261016-05/image-controls-run.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-storage-identities-20261016-05/image-controls.csv: no unambiguous named header; cells retained by position, column meanings need review
- sch-storage-identities-20261016-05/image-controls-build.json.gz: JSON parsing failed; preserved diagnostic lines only
- sch-storage-identities-20261016-05/fields-before.csv: no unambiguous named header; cells retained by position, column meanings need review
- sch-storage-identities-20261016-05/fields-after.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sch-storage-identities-20261016-05.001.csv](sch-storage-identities-20261016-05.001.csv), [sch-storage-identities-20261016-05.002.csv](sch-storage-identities-20261016-05.002.csv).
