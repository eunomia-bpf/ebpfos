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
- `v-loop-pointer-facts-6531-20261006/summary.json`: type_stats.candidate.proof_applications_or_consumer_counts.native_pointer_reads=186
- `v-loop-pointer-facts-6531-20261006/targets.tsv`: rows=59
- `v-loop-pointer-facts-6531-20261006/void-regressions.log`: load and call native facts survive void aliases; genuine void return excluded; 2000 native differential inputs PASS; host diagnostic only

The extract contains 29,548 observation/field/table rows from 278 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,428 regular files and read 2,792 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-loop-pointer-facts-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-loop-pointer-facts-6531-20261006.tar.gz.001.csv](v-loop-pointer-facts-6531-20261006.tar.gz.001.csv), [v-loop-pointer-facts-6531-20261006.tar.gz.002.csv](v-loop-pointer-facts-6531-20261006.tar.gz.002.csv), [v-loop-pointer-facts-6531-20261006.tar.gz.003.csv](v-loop-pointer-facts-6531-20261006.tar.gz.003.csv), [v-loop-pointer-facts-6531-20261006.tar.gz.004.csv](v-loop-pointer-facts-6531-20261006.tar.gz.004.csv).
