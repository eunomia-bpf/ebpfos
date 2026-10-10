# v-inline-containers-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-inline-containers-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 24,862,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `results/v-inline-containers-6531-20261006.tar.gz` contains both effective
> recipes, 82 newly emitted objects, pass artifacts/sources, compiler logs,
> host tests and LLVM origin diagnostics, all three guest transcripts, form
> audits and the complete table. Earlier container/enclosing/join/per-CPU/
> definition archives supply the reused objects, protected compiler and exact
> source cuts; this archive retains their hashes instead of duplicating IR.

Recorded command/input/tool observations:

- `v-inline-containers-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-inline-containers-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-inline-containers-6531-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-inline-containers-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-inline-containers-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-inline-containers-6531-20261006/btf-inline-containers-6531-20261006.tsv`: rows=1006
- `v-inline-containers-6531-20261006/btf-inline-containers-6531-20261006.tsv`: counts.control_stage.built=790
- `v-inline-containers-6531-20261006/btf-inline-containers-6531-20261006.tsv`: counts.control_stage.codegen=137
- `v-inline-containers-6531-20261006/targets.tsv`: outcomes[38].reason=
- `v-inline-containers-6531-20261006/targets.tsv`: outcomes[39].reason=
- `v-inline-containers-6531-20261006/targets.tsv`: outcomes[40].reason=

The extract contains 27,344 observation/field/table rows from 219 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4,102 regular files and read 2,118 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-inline-containers-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-inline-containers-6531-20261006.tar.gz.001.csv](v-inline-containers-6531-20261006.tar.gz.001.csv), [v-inline-containers-6531-20261006.tar.gz.002.csv](v-inline-containers-6531-20261006.tar.gz.002.csv), [v-inline-containers-6531-20261006.tar.gz.003.csv](v-inline-containers-6531-20261006.tar.gz.003.csv), [v-inline-containers-6531-20261006.tar.gz.004.csv](v-inline-containers-6531-20261006.tar.gz.004.csv).
