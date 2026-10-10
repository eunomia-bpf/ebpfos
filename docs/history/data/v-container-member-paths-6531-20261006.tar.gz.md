# v-container-member-paths-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-container-member-paths-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 34,656,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `71aa4d5e` recovers a loaded pointer type when every finite field-index choice
> names an exact native field with the same pointee ID and offset. LLVM API
> checks cover PHIs/selects, scaling, boolean extension, truncation, overflow,
> tags and exclusions; 2,000 native differentials and existing regressions pass.
> All **33 container / 24 scalar** targets build in both arms. Three additional
> container reads change two executables: `begin_new_exec` next hits native
> `down_write` permission; `insert_vmap_area` advances from offset −16 to a
> later enclosing access at offset 32. **Zero additional functions pass load
> or run composed.** Stock KVM: **790 built / 22 accepted**, candidate classes
> **62/45/661**, control **63/45/660**; residual container/scalar failures
> **32/24**. Composition: unchanged **22 bound / 20 clean running / 4,604
> compiled calls / zero fallbacks**, native-equal BusyBox output. Both full
> instruction-form audits are clean.
> Report,
> complete table.
> Raw: `results/v-container-member-paths-6531-20261006.tar.gz`.
> **End counts: 22 accepted, classes 62/45/661; 20 clean composed; new admissions 0.**

Recorded command/input/tool observations:

- `v-container-member-paths-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-container-member-paths-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-container-member-paths-6531-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-container-member-paths-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-container-member-paths-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-container-member-paths-6531-20261006/10604-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":19,"global_import_types":0,"global_storage_roots":0,"import_prototypes":10,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_variable_pointer_results":0,"pointer_values":32,"prototypes":0,"unused_pointer_operands":0}
- `v-container-member-paths-6531-20261006/10929-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":11,"global_import_types":0,"global_storage_roots":0,"import_prototypes":4,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_variable_pointer_results":0,"pointer_values":9,"prototypes":0,"unused_pointer_operands":0}
- `v-container-member-paths-6531-20261006/12133-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"global_import_types":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":0,"native_variable_pointer_results":0,"pointer_values":2,"prototypes":0,"unused_pointer_operands":0}
- `v-container-member-paths-6531-20261006.tar.gz:artifact-counts`: member_bytes=93438104
- `v-container-member-paths-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=6
- `v-container-member-paths-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=114

The extract contains 34,372 observation/field/table rows from 272 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,287 regular files and read 2,737 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-container-member-paths-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-container-member-paths-6531-20261006.tar.gz.001.csv](v-container-member-paths-6531-20261006.tar.gz.001.csv), [v-container-member-paths-6531-20261006.tar.gz.002.csv](v-container-member-paths-6531-20261006.tar.gz.002.csv), [v-container-member-paths-6531-20261006.tar.gz.003.csv](v-container-member-paths-6531-20261006.tar.gz.003.csv), [v-container-member-paths-6531-20261006.tar.gz.004.csv](v-container-member-paths-6531-20261006.tar.gz.004.csv), [v-container-member-paths-6531-20261006.tar.gz.005.csv](v-container-member-paths-6531-20261006.tar.gz.005.csv).
