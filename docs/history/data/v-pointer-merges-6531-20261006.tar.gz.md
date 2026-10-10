# v-pointer-merges-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/v-pointer-merges-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 31,600,640 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `7c3965fe` extends the experimental C++ LLVM/libbpf read consumer through
> PHI/select joins whose native pointer origins all agree. Host structural
> checks and 2,000 native differentials pass, including null guards and actual
> null-join exclusion. Fresh paired replay compiles all 84 scalar targets;
> both arms rewrite 44 reads in 12 roots, with **zero additional eligible joins**.
> All 84 paired objects are byte-identical. Both full stock KVM loads remain
> **790/22**, classes **126/43/599**, with no paired diagnostic changes;
> **zero target functions move past load**. Default recipe unchanged.
> Composition: **22 bound / 21 clean running / 4,839 calls / zero fallbacks**,
> native-equal BusyBox output; admitted objects are unchanged reused objects.
> Both full form audits are clean. Report,
> complete table.
> Raw: `results/v-pointer-merges-6531-20261006.tar.gz`.
> **End counts: 22 accepted, classes 126/43/599; 21 clean composed; V gain 0.**

Recorded command/input/tool observations:

- `v-pointer-merges-6531-20261006/candidate-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-pointer-merges-6531-20261006/candidate-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-pointer-merges-6531-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-pointer-merges-6531-20261006/candidate-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-pointer-merges-6531-20261006/candidate-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-pointer-merges-6531-20261006/archive-content.sha256.json`: compiler/btf_container_pass.cpp=622d1d629bd801ad959498f90b9a8ebfa47c64e41049fba221e0518feb9e6b18
- `v-pointer-merges-6531-20261006/archive-content.sha256.json`: compiler/btf_type_pass.cpp=0cdbe1839e4f6159d9d19922785b12fdf60df7286f49fdf2dd362f2b129404a9
- `v-pointer-merges-6531-20261006/archive-content.sha256.json`: driver/compose_admitted.c=2d5b31ddb3b16785bf7005dbecbdfe387c7cc0c5cf25c8a7dcfb611780f26e92
- `v-pointer-merges-6531-20261006.tar.gz:artifact-counts`: member_bytes=84557342
- `v-pointer-merges-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=21
- `v-pointer-merges-6531-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=84

The extract contains 61,342 observation/field/table rows from 1172 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8,096 regular files and read 4,562 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-pointer-merges-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-pointer-merges-6531-20261006.tar.gz.001.csv](v-pointer-merges-6531-20261006.tar.gz.001.csv), [v-pointer-merges-6531-20261006.tar.gz.002.csv](v-pointer-merges-6531-20261006.tar.gz.002.csv), [v-pointer-merges-6531-20261006.tar.gz.003.csv](v-pointer-merges-6531-20261006.tar.gz.003.csv), [v-pointer-merges-6531-20261006.tar.gz.004.csv](v-pointer-merges-6531-20261006.tar.gz.004.csv), [v-pointer-merges-6531-20261006.tar.gz.005.csv](v-pointer-merges-6531-20261006.tar.gz.005.csv), [v-pointer-merges-6531-20261006.tar.gz.006.csv](v-pointer-merges-6531-20261006.tar.gz.006.csv), [v-pointer-merges-6531-20261006.tar.gz.007.csv](v-pointer-merges-6531-20261006.tar.gz.007.csv), [v-pointer-merges-6531-20261006.tar.gz.008.csv](v-pointer-merges-6531-20261006.tar.gz.008.csv).
