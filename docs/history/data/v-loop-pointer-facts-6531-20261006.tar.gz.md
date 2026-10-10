# v-loop-pointer-facts-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-loop-pointer-facts-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 35,045,376 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `c2ef0bbb` proves a loop PHI from a known incoming native address and checks
> all backedges against that private hypothesis. Loads through selected field
> addresses require equal native pointee IDs and offsets. The new fixture
> checks linked/nullable/selected traversal, guards, exclusions and 2,000 native
> differentials; existing regressions pass. Fresh paired replay builds all
> **35 container / 24 scalar** targets. Four additional container reads change
> two executables and clear two first container errors; both next logs end at
> store instructions. **Zero additional functions pass load or run composed.**
> Stock KVM: **790 built / 22 accepted**, candidate classes **63/45/660**,
> control **65/45/658**; residual container/scalar failures **33/24**.
> Composition: unchanged **22 bound / 20 clean running / 1,895 compiled calls /
> zero fallbacks**, native-equal BusyBox output. Both full form audits are clean.
> Report,
> complete table.
> Raw: `results/v-loop-pointer-facts-6531-20261006.tar.gz`.
> **End counts: 22 accepted, classes 63/45/660; 20 clean composed; new admissions 0.**

Recorded command/input/tool observations:

- `v-loop-pointer-facts-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-loop-pointer-facts-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-loop-pointer-facts-6531-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-loop-pointer-facts-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-loop-pointer-facts-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-loop-pointer-facts-6531-20261006/11844-candidate-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":10,"global_import_types":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":1,"native_variable_pointer_results":0,"pointer_values":19,"prototypes":0,"unused_pointer_operands":0}
- `v-loop-pointer-facts-6531-20261006/11844-recorded-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":10,"global_import_types":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"native_variable_pointer_results":0,"pointer_values":12,"prototypes":0,"unused_pointer_operands":0}
- `v-loop-pointer-facts-6531-20261006/12307-recorded-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":7,"global_import_types":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"native_variable_pointer_results":0,"pointer_values":10,"prototypes":0,"unused_pointer_operands":0}
- `v-loop-pointer-facts-6531-20261006.tar.gz:artifact-counts`: member_bytes=94582873
- `v-loop-pointer-facts-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=5
- `v-loop-pointer-facts-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=118

The extract contains 33,591 observation/field/table rows from 279 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,428 regular files and read 2,793 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-loop-pointer-facts-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-loop-pointer-facts-6531-20261006.tar.gz.001.csv](v-loop-pointer-facts-6531-20261006.tar.gz.001.csv), [v-loop-pointer-facts-6531-20261006.tar.gz.002.csv](v-loop-pointer-facts-6531-20261006.tar.gz.002.csv), [v-loop-pointer-facts-6531-20261006.tar.gz.003.csv](v-loop-pointer-facts-6531-20261006.tar.gz.003.csv), [v-loop-pointer-facts-6531-20261006.tar.gz.004.csv](v-loop-pointer-facts-6531-20261006.tar.gz.004.csv), [v-loop-pointer-facts-6531-20261006.tar.gz.005.csv](v-loop-pointer-facts-6531-20261006.tar.gz.005.csv).
