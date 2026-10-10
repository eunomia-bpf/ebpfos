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
- `v-union-containers-6531-20261006/union-tests.log`: types {'call_parameters': 0, 'container_relations': 0, 'field_accesses': 8, 'global_import_types': 0, 'global_storage_roots': 0, 'import_prototypes': 0, 'integer_pointer_values': 2, 'koperation_pointer_results': 0, 'loop_pointer_values': 0, 'native_variable_pointer_results': 0, 'pointer_values': 16, 'prototypes': 0, 'unused_pointer_operands': 0}
- `v-union-containers-6531-20261006/union-tests.log`: union and nested union embedding, zero offset and volatile reads recovered; pointer/array alternatives, bitfields, wrong offsets and atomic accesses excluded; source guards/stores and read attributes preserved; idempotent; 2000 native differential pairs PASS; host diagnostic only
- `v-union-containers-6531-20261006/void-regressions.log`: load and call native facts survive void aliases; genuine void return excluded; 2000 native differential inputs PASS; host diagnostic only

The extract contains 29,585 observation/field/table rows from 263 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,091 regular files and read 2,622 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-union-containers-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-union-containers-6531-20261006.tar.gz.001.csv](v-union-containers-6531-20261006.tar.gz.001.csv), [v-union-containers-6531-20261006.tar.gz.002.csv](v-union-containers-6531-20261006.tar.gz.002.csv), [v-union-containers-6531-20261006.tar.gz.003.csv](v-union-containers-6531-20261006.tar.gz.003.csv), [v-union-containers-6531-20261006.tar.gz.004.csv](v-union-containers-6531-20261006.tar.gz.004.csv).
