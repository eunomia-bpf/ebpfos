# v-container-aliases-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-container-aliases-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 33,431,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `0332f676` retains an enclosing-record view across PHIs/selects only when all
> incoming addresses share the same SSA root and constant offset. LLVM API
> checks cover 11 alias cases, exclusions, guards, stores, atomic/volatile
> semantics and idempotence; 2,000 native differential pairs and existing
> regressions pass. All **32 container / 24 scalar** targets build in both arms;
> all 56 control objects exactly match the preceding census. One additional
> read clears `insert_vmap_area`'s offset-32 enclosing-type error; its next
> verifier log ends at a store. **Zero additional functions pass load or run
> composed.** Stock KVM: **790 built / 22 accepted**, candidate classes
> **61/45/662**, control **62/45/661**; residual container/scalar failures
> **31/24**. Composition: unchanged **22 bound / 20 clean running / 4,850
> compiled calls / zero fallbacks**, native-equal BusyBox output. Both full
> instruction-form audits are clean; the upstream classifier is unchanged.
> Report,
> complete table.
> Raw: `results/v-container-aliases-6531-20261006.tar.gz` (content hashes and
> compression verified; completed variants removed).
> **End counts: 22 accepted, classes 61/45/662; 20 clean composed; new admissions 0.**

Recorded command/input/tool observations:

- `v-container-aliases-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-container-aliases-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-container-aliases-6531-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-container-aliases-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-container-aliases-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-container-aliases-6531-20261006/12307-candidate-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":7,"global_import_types":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":1,"native_variable_pointer_results":0,"pointer_values":19,"prototypes":0,"unused_pointer_operands":0}
- `v-container-aliases-6531-20261006/12307-control-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":7,"global_import_types":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":1,"native_variable_pointer_results":0,"pointer_values":19,"prototypes":0,"unused_pointer_operands":0}
- `v-container-aliases-6531-20261006/alias-tests.log`: types {'call_parameters': 0, 'container_relations': 0, 'field_accesses': 2, 'global_import_types': 0, 'global_storage_roots': 0, 'import_prototypes': 0, 'integer_pointer_values': 1, 'koperation_pointer_results': 0, 'loop_pointer_values': 0, 'native_variable_pointer_results': 0, 'pointer_values': 40, 'prototypes': 0, 'unused_pointer_operands': 0}
- `v-container-aliases-6531-20261006.tar.gz:artifact-counts`: member_bytes=89804985
- `v-container-aliases-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=7
- `v-container-aliases-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=112

The extract contains 33,872 observation/field/table rows from 269 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,163 regular files and read 2,654 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-container-aliases-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-container-aliases-6531-20261006.tar.gz.001.csv](v-container-aliases-6531-20261006.tar.gz.001.csv), [v-container-aliases-6531-20261006.tar.gz.002.csv](v-container-aliases-6531-20261006.tar.gz.002.csv), [v-container-aliases-6531-20261006.tar.gz.003.csv](v-container-aliases-6531-20261006.tar.gz.003.csv), [v-container-aliases-6531-20261006.tar.gz.004.csv](v-container-aliases-6531-20261006.tar.gz.004.csv), [v-container-aliases-6531-20261006.tar.gz.005.csv](v-container-aliases-6531-20261006.tar.gz.005.csv).
