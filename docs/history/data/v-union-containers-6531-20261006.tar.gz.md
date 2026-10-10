# v-union-containers-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-union-containers-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 33,312,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `ac23a062` follows native struct/union embedding paths while preserving exact
> constant offsets and storage-graph checks. Pointer/array alternatives,
> bitfields and wrong offsets remain excluded. Five union-container reads,
> LLVM API address/guard/attribute checks, idempotence, 2,000 native
> differential pairs and existing regressions pass. All **31 container / 24
> scalar** targets build in both arms; all 55 control objects exactly match
> the preceding census. Five folio reads clear `free_tail_page_prepare`'s
> offset-80 page error; its next failure is native `bad_page` permission.
> **No fresh target passes load or runs composed.** Stock KVM: **790 built /
> 22 accepted**, candidate classes **60/45/663**, control **61/45/662**;
> residual container/scalar failures **30/24**. Composition: unchanged **22
> bound**, observing **21 clean providers / 4,164 compiled calls / zero
> fallbacks**, native-equal BusyBox output. `kernfs_active` is exercised this
> run; this sample variation adds no admitted provider. Both full
> instruction-form audits are clean; the upstream classifier is unchanged.
> Report,
> complete table.
> Raw: `results/v-union-containers-6531-20261006.tar.gz` (content hashes and
> compression verified; completed variants removed).
> **End counts: 22 accepted, classes 60/45/663; 21 clean composed; new admissions 0.**

Recorded command/input/tool observations:

- `v-union-containers-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-union-containers-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-union-containers-6531-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-union-containers-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-union-containers-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-union-containers-6531-20261006/10604-control-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":19,"global_import_types":0,"global_storage_roots":0,"import_prototypes":10,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_variable_pointer_results":0,"pointer_values":32,"prototypes":0,"unused_pointer_operands":0}
- `v-union-containers-6531-20261006/11177-control-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":17,"global_import_types":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_variable_pointer_results":0,"pointer_values":9,"prototypes":0,"unused_pointer_operands":0}
- `v-union-containers-6531-20261006/12133-control-origins.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"global_import_types":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":0,"native_variable_pointer_results":0,"pointer_values":2,"prototypes":0,"unused_pointer_operands":0}
- `v-union-containers-6531-20261006.tar.gz:artifact-counts`: member_bytes=89672857
- `v-union-containers-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=8
- `v-union-containers-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=110

The extract contains 33,628 observation/field/table rows from 264 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,091 regular files and read 2,623 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-union-containers-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-union-containers-6531-20261006.tar.gz.001.csv](v-union-containers-6531-20261006.tar.gz.001.csv), [v-union-containers-6531-20261006.tar.gz.002.csv](v-union-containers-6531-20261006.tar.gz.002.csv), [v-union-containers-6531-20261006.tar.gz.003.csv](v-union-containers-6531-20261006.tar.gz.003.csv), [v-union-containers-6531-20261006.tar.gz.004.csv](v-union-containers-6531-20261006.tar.gz.004.csv), [v-union-containers-6531-20261006.tar.gz.005.csv](v-union-containers-6531-20261006.tar.gz.005.csv).
