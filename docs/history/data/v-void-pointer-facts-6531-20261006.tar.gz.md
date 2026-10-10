# v-void-pointer-facts-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-void-pointer-facts-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 35,504,128 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `430623ad` prevents pointee-ID-zero debug aliases from blocking native field
> or return facts. A two-origin host fixture reproduces the control failure,
> checks both recovered types and an opaque-return exclusion, and passes 2,000
> native differentials. Existing regressions pass. Kernel LLVM inspection
> confirms `pid_delete_dentry` now carries the native inode fact; its enclosing
> proc-inode view remains missing. Fresh paired replay builds all **35 container /
> 24 scalar** targets; all 59 objects are byte-identical, with no diagnostic or
> admission changes. **Zero additional functions pass load or run composed.**
> Stock KVM: **790 built / 22 accepted**, classes **65/45/658** in both arms.
> Composition: **22 bound / 20 clean running / 1,882 compiled calls / zero
> fallbacks**, native-equal BusyBox output. `kernfs_active` and
> `tracefs_d_revalidate` are unexercised; the prior run exercised 21 with the
> same admitted objects. Both full form audits are clean. An initial initramfs
> preparation failure and the successful retry are retained.
> Report,
> complete table.
> Raw: `results/v-void-pointer-facts-6531-20261006.tar.gz`.
> **End counts: 22 accepted, classes 65/45/658; 20 clean composed; new admissions 0.**

Recorded command/input/tool observations:

- `v-void-pointer-facts-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-void-pointer-facts-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-void-pointer-facts-6531-20261006/composed/guest-wire.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-void-pointer-facts-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-void-pointer-facts-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-void-pointer-facts-6531-20261006/btf-void-pointer-facts-6531-20261006.tsv`: rows=1006
- `v-void-pointer-facts-6531-20261006/btf-void-pointer-facts-6531-20261006.tsv`: counts.control_stage.built=790
- `v-void-pointer-facts-6531-20261006/btf-void-pointer-facts-6531-20261006.tsv`: counts.control_stage.codegen=137
- `v-void-pointer-facts-6531-20261006/view-diagnostics/6305.log`: {"call_parameters":0,"container_relations":0,"field_accesses":10,"global_import_types":0,"global_storage_roots":1,"import_prototypes":2,"integer_pointer_values":0,"koperation_pointer_results":0,"native_variable_pointer_results":0,"pointer_values":10,"prototypes":0,"unused_pointer_operands":0}
- `v-void-pointer-facts-6531-20261006/view-diagnostics/6312.log`: {"call_parameters":0,"container_relations":0,"field_accesses":9,"global_import_types":0,"global_storage_roots":1,"import_prototypes":2,"integer_pointer_values":0,"koperation_pointer_results":0,"native_variable_pointer_results":0,"pointer_values":9,"prototypes":0,"unused_pointer_operands":0}
- `v-void-pointer-facts-6531-20261006/void-tests.log`: load and call native facts survive void aliases; genuine void return excluded; 2000 native differential inputs PASS; host diagnostic only

The extract contains 29,473 observation/field/table rows from 279 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,463 regular files and read 2,825 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-void-pointer-facts-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-void-pointer-facts-6531-20261006.tar.gz.001.csv](v-void-pointer-facts-6531-20261006.tar.gz.001.csv), [v-void-pointer-facts-6531-20261006.tar.gz.002.csv](v-void-pointer-facts-6531-20261006.tar.gz.002.csv), [v-void-pointer-facts-6531-20261006.tar.gz.003.csv](v-void-pointer-facts-6531-20261006.tar.gz.003.csv), [v-void-pointer-facts-6531-20261006.tar.gz.004.csv](v-void-pointer-facts-6531-20261006.tar.gz.004.csv).
