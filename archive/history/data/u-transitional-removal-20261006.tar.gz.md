# u-transitional-removal-20261006.tar.gz

Recorded 2026-10-10 from `results/u-transitional-removal-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 4,161,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md):

> Raw logs: `results/u-transitional-removal-20261006/`. Kernel build cache:
> `.build/u-endstate-kernel/`; compiler cache: `.build/u-endstate-compiler/`.
> Obsolete own kernel/pilot caches were removed; historical generators were
> neither restored nor called. No large image or whole-kernel IR was put in results.

Recorded command/input/tool observations:

- `u-transitional-removal-20261006/private-helpers/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /workspaces/repository/.build/u-endstate-compiler/private-helpers/source.c -o /workspaces/repository/.build/u-endstate-compiler/private-helpers/source.bc
- `u-transitional-removal-20261006/private-helpers/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/u-endstate-compiler/x86.so -passes=p-x86-lower,verify /workspaces/repository/.build/u-endstate-compiler/private-helpers/source.bc -o /workspaces/repository/.build/u-endstate-compiler/private-helpers/before.bc
- `u-transitional-removal-20261006/private-helpers/commands.log`: P_X86_LOWER changed=1 unmapped=0

Observed results (source statements, including failed attempts):

- `u-transitional-removal-20261006/runtime-test.log`: COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6
- `u-transitional-removal-20261006/unit-pointees/fields-refusal.log`: component unit source type mismatch: foo
- `u-transitional-removal-20261006/koperation-types-test.log`: KOPERATION_TYPES_PASS positive=3 excluded=8 null_tests_preserved=11
- `u-transitional-removal-20261006/koperation-types-test.log`: {"call_parameters": 0, "container_relations": 0, "field_accesses": 6, "global_import_types": 0, "global_storage_roots": 0, "import_prototypes": 0, "integer_pointer_values": 5, "koperation_pointer_results": 3, "loop_pointer_values": 0, "pointer_values": 15, "prototypes": 0, "unused_pointer_operands": 0}
- `u-transitional-removal-20261006/entry-tests.log`: COMPONENT_CLOSURE_ENTRYPOINTS_HOST_PASS entry_one_helpers=1 entry_two_helpers=2 shared_helper=1 unreachable_excluded=1 fail_closed=1 unused_imports_allowed=1 unresolved_import_rejected=1
- `u-transitional-removal-20261006/entry-tests.log`: COMPONENT_CLOSURE_ENTRYPOINTS_CHECK_PASS entries=2 helpers=2 object=ONE
- `u-transitional-removal-20261006/unit-constants.log`: LK_UNIT_CONSTANTS_HOST_PASS equivalent Clang/per-function aggregate constants coalesced; 20 host results; layout/value/GEP/symbol/writable conflicts refused; KVM unmeasured

The extract contains 734 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 77 regular files and read 63 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-transitional-removal-20261006.tar.gz.001.csv](u-transitional-removal-20261006.tar.gz.001.csv).
