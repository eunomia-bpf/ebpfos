# v-scalar-origins-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-scalar-origins-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 48,660,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `84583b2e` carries native VAR storage facts through the LLVM per-CPU helper
> and subsequent full-width pointer loads. The experimental readonly consumer
> remains opt-in. All 84 scalar targets compile in both paired arms; 244
> additional reads are typed and 66 paired executables change. The rule clears
> 57 first scalar errors, but **zero additional functions pass load**.
> Stock KVM: **790 built / 22 accepted**, candidate classes **71/45/652**,
> control **123/44/601**; residual scalar/container first failures **24/41**.
> Composition: unchanged **22 bound / 21 clean running / 4,386 calls /
> zero fallbacks**, native-equal BusyBox output. Eight provenance fixtures and
> existing BTF regressions pass; both full instruction-form audits are clean.
> Report,
> complete table.
> Raw: `results/v-scalar-origins-6531-20261006.tar.gz`.
> **End counts: 22 accepted, classes 71/45/652; 21 clean composed; V gain 0.**

Recorded command/input/tool observations:

- `v-scalar-origins-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-scalar-origins-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-scalar-origins-6531-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-scalar-origins-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-scalar-origins-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-scalar-origins-6531-20261006/candidate-build.tsv`: rows=1006
- `v-scalar-origins-6531-20261006/candidate-build.tsv`: counts.stage.built=790
- `v-scalar-origins-6531-20261006/candidate-build.tsv`: counts.stage.codegen=137
- `v-scalar-origins-6531-20261006.tar.gz:artifact-counts`: member_bytes=131179340
- `v-scalar-origins-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=168
- `v-scalar-origins-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=6

The extract contains 40,052 observation/field/table rows from 380 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7,744 regular files and read 3,981 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-scalar-origins-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-scalar-origins-6531-20261006.tar.gz.001.csv](v-scalar-origins-6531-20261006.tar.gz.001.csv), [v-scalar-origins-6531-20261006.tar.gz.002.csv](v-scalar-origins-6531-20261006.tar.gz.002.csv), [v-scalar-origins-6531-20261006.tar.gz.003.csv](v-scalar-origins-6531-20261006.tar.gz.003.csv), [v-scalar-origins-6531-20261006.tar.gz.004.csv](v-scalar-origins-6531-20261006.tar.gz.004.csv), [v-scalar-origins-6531-20261006.tar.gz.005.csv](v-scalar-origins-6531-20261006.tar.gz.005.csv).
