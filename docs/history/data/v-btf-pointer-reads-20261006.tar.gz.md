# v-btf-pointer-reads-20261006.tar.gz

Recorded 2026-10-10 from `results/v-btf-pointer-reads-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 348,241,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The optional C++ LLVM/libbpf pass in `c42ba29d` types 109 reads in 40 cuts;
> eight host cases pass, including preservation of original pointer null tests.
> Corrected stock KVM on the frozen 1,062-root matching cohort admits **21/791**,
> classes **203/46/521**, with no verdict changes. KVM binds 21, exercises and
> runs 19 cleanly, with **5,140 compiled calls / zero fallbacks** and native
> BusyBox equality. Both already-admitted rewritten providers run. The extra
> exercised provider has unchanged executable bytes; **V gain 0**. The initial
> wrong-runtime-address-table variant is excluded and retained as a diagnostic.
> Correction: actual BTF-ID matching finds `KF_NORETURN` on the old recipe's
> private fatal-call terminal, so it is valid. Zero new indirect-call forms or
> reserved-register operands occur. The original
> 1,031 cohort is not rerun and remains last verified **9/784**, **24/17/734**.
> See the report, its native KOperation return-type
> handoff, and the complete comparison.
> Raw: `results/v-btf-pointer-reads-20261006.tar.gz`.
> **End counts: original last verified 9 accepted (24/17/734); frozen matching
> 21 accepted (203/46/521); 19 clean composed, V gain 0.**

Recorded command/input/tool observations:

- `v-btf-pointer-reads-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:56:21 UTC 2026
- `v-btf-pointer-reads-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:56:21 UTC 2026
- `v-btf-pointer-reads-20261006/invalid-runtime-symbol-table/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:56:21 UTC 2026

Observed results (source statements, including failed attempts):

- `v-btf-pointer-reads-20261006/composed/build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=50
- `v-btf-pointer-reads-20261006/composed/build.tsv`: counts.reason.LLVM ERROR: publish_entry_nonstruct_pointer_result=29
- `v-btf-pointer-reads-20261006/archive-files.sha256.json`: producers/final/runtime/compose_admitted.c=2d5b31ddb3b16785bf7005dbecbdfe387c7cc0c5cf25c8a7dcfb611780f26e92
- `v-btf-pointer-reads-20261006/archive-files.sha256.json`: producers/final/tools/componentizer/btf_type_pass.cpp=659c7d7823132c4f87ba8e3858e5783667aa18f49194ad39583ab22f7e273a14
- `v-btf-pointer-reads-20261006/cited-ir/build.tsv`: rows=1
- `v-btf-pointer-reads-20261006.tar.gz:artifact-counts`: member_bytes=669437298
- `v-btf-pointer-reads-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=791
- `v-btf-pointer-reads-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=16

The extract contains 181,362 observation/field/table rows from 4075 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 76,961 regular files and read 40,104 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-btf-pointer-reads-20261006/comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-pointer-reads-20261006/invalid-runtime-symbol-table/comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-pointer-reads-20261006/native-pointer-result-prototypes.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-pointer-reads-20261006.tar.gz.001.csv](v-btf-pointer-reads-20261006.tar.gz.001.csv), [v-btf-pointer-reads-20261006.tar.gz.002.csv](v-btf-pointer-reads-20261006.tar.gz.002.csv), [v-btf-pointer-reads-20261006.tar.gz.003.csv](v-btf-pointer-reads-20261006.tar.gz.003.csv), [v-btf-pointer-reads-20261006.tar.gz.004.csv](v-btf-pointer-reads-20261006.tar.gz.004.csv), [v-btf-pointer-reads-20261006.tar.gz.005.csv](v-btf-pointer-reads-20261006.tar.gz.005.csv), [v-btf-pointer-reads-20261006.tar.gz.006.csv](v-btf-pointer-reads-20261006.tar.gz.006.csv), [v-btf-pointer-reads-20261006.tar.gz.007.csv](v-btf-pointer-reads-20261006.tar.gz.007.csv), [v-btf-pointer-reads-20261006.tar.gz.008.csv](v-btf-pointer-reads-20261006.tar.gz.008.csv), [v-btf-pointer-reads-20261006.tar.gz.009.csv](v-btf-pointer-reads-20261006.tar.gz.009.csv), [v-btf-pointer-reads-20261006.tar.gz.010.csv](v-btf-pointer-reads-20261006.tar.gz.010.csv), [v-btf-pointer-reads-20261006.tar.gz.011.csv](v-btf-pointer-reads-20261006.tar.gz.011.csv), [v-btf-pointer-reads-20261006.tar.gz.012.csv](v-btf-pointer-reads-20261006.tar.gz.012.csv), [v-btf-pointer-reads-20261006.tar.gz.013.csv](v-btf-pointer-reads-20261006.tar.gz.013.csv), [v-btf-pointer-reads-20261006.tar.gz.014.csv](v-btf-pointer-reads-20261006.tar.gz.014.csv), [v-btf-pointer-reads-20261006.tar.gz.015.csv](v-btf-pointer-reads-20261006.tar.gz.015.csv), [v-btf-pointer-reads-20261006.tar.gz.016.csv](v-btf-pointer-reads-20261006.tar.gz.016.csv), [v-btf-pointer-reads-20261006.tar.gz.017.csv](v-btf-pointer-reads-20261006.tar.gz.017.csv), [v-btf-pointer-reads-20261006.tar.gz.018.csv](v-btf-pointer-reads-20261006.tar.gz.018.csv), [v-btf-pointer-reads-20261006.tar.gz.019.csv](v-btf-pointer-reads-20261006.tar.gz.019.csv), [v-btf-pointer-reads-20261006.tar.gz.020.csv](v-btf-pointer-reads-20261006.tar.gz.020.csv), [v-btf-pointer-reads-20261006.tar.gz.021.csv](v-btf-pointer-reads-20261006.tar.gz.021.csv), [v-btf-pointer-reads-20261006.tar.gz.022.csv](v-btf-pointer-reads-20261006.tar.gz.022.csv), [v-btf-pointer-reads-20261006.tar.gz.023.csv](v-btf-pointer-reads-20261006.tar.gz.023.csv), [v-btf-pointer-reads-20261006.tar.gz.024.csv](v-btf-pointer-reads-20261006.tar.gz.024.csv), [v-btf-pointer-reads-20261006.tar.gz.025.csv](v-btf-pointer-reads-20261006.tar.gz.025.csv), [v-btf-pointer-reads-20261006.tar.gz.026.csv](v-btf-pointer-reads-20261006.tar.gz.026.csv), [v-btf-pointer-reads-20261006.tar.gz.027.csv](v-btf-pointer-reads-20261006.tar.gz.027.csv).
