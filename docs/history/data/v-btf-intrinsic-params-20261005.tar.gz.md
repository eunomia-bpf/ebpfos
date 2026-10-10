# v-btf-intrinsic-params-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-intrinsic-params-20261005.tar.gz`. Run date 2026-10-05 (name); lane V; stored allocation 388,067,328 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: `results/v-btf-record-access-20261005.tar.gz`. The cited focused
> `14716-control.bc` and `14716-candidate.bc` preserve the actual codegen inputs;
> read-only LLVM/libbpf diagnoses locate the lost call contract. Full source IR
> and images stay outside results. Original emitted objects are referenced by
> their recorded hashes in `results/v-btf-intrinsic-params-20261005.tar.gz`.
> Python only orchestrates compilers/KVM and reads results.

Recorded command/input/tool observations:

- `v-btf-intrinsic-params-20261005/focused-final-load-before-signature-remap/guest-wire.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-intrinsic-params-20261005/focused-final-load-before-signature-remap/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-intrinsic-params-20261005/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026

Observed results (source statements, including failed attempts):

- `v-btf-intrinsic-params-20261005/focused-final/outcomes.tsv`: counts.first_failure_stage.=2
- `v-btf-intrinsic-params-20261005/focused-final/outcomes.tsv`: counts.first_failure.=2
- `v-btf-intrinsic-params-20261005/focused-final/koperation-data/opcode-manifest.tsv`: rows=20
- `v-btf-intrinsic-params-20261005/focused-final/koperation-data/opcode-manifest.tsv`: counts.mc_opcode.PAUSE=1
- `v-btf-intrinsic-params-20261005/focused-final/koperation-data/opcode-manifest.tsv`: counts.mc_opcode.PUSHF64=1
- `v-btf-intrinsic-params-20261005.tar.gz:artifact-counts`: member_bytes=1226367149
- `v-btf-intrinsic-params-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1539
- `v-btf-intrinsic-params-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=37

The extract contains 367,578 observation/field/table rows from 3897 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 66,648 regular files and read 34,420 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-btf-intrinsic-params-20261005/runtime-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-intrinsic-params-20261005/btf-step-scopes-20261005.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-intrinsic-params-20261005/original-terminal-source-scan.tsv: 2 rows disagree with the table header
- v-btf-intrinsic-params-20261005/original-terminal-source-scan.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-intrinsic-params-20261005/terminal-source-scan.tsv: 2 rows disagree with the table header
- v-btf-intrinsic-params-20261005/terminal-source-scan.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-intrinsic-params-20261005.tar.gz.001.csv](v-btf-intrinsic-params-20261005.tar.gz.001.csv), [v-btf-intrinsic-params-20261005.tar.gz.002.csv](v-btf-intrinsic-params-20261005.tar.gz.002.csv), [v-btf-intrinsic-params-20261005.tar.gz.003.csv](v-btf-intrinsic-params-20261005.tar.gz.003.csv), [v-btf-intrinsic-params-20261005.tar.gz.004.csv](v-btf-intrinsic-params-20261005.tar.gz.004.csv), [v-btf-intrinsic-params-20261005.tar.gz.005.csv](v-btf-intrinsic-params-20261005.tar.gz.005.csv), [v-btf-intrinsic-params-20261005.tar.gz.006.csv](v-btf-intrinsic-params-20261005.tar.gz.006.csv), [v-btf-intrinsic-params-20261005.tar.gz.007.csv](v-btf-intrinsic-params-20261005.tar.gz.007.csv), [v-btf-intrinsic-params-20261005.tar.gz.008.csv](v-btf-intrinsic-params-20261005.tar.gz.008.csv), [v-btf-intrinsic-params-20261005.tar.gz.009.csv](v-btf-intrinsic-params-20261005.tar.gz.009.csv), [v-btf-intrinsic-params-20261005.tar.gz.010.csv](v-btf-intrinsic-params-20261005.tar.gz.010.csv), [v-btf-intrinsic-params-20261005.tar.gz.011.csv](v-btf-intrinsic-params-20261005.tar.gz.011.csv), [v-btf-intrinsic-params-20261005.tar.gz.012.csv](v-btf-intrinsic-params-20261005.tar.gz.012.csv), [v-btf-intrinsic-params-20261005.tar.gz.013.csv](v-btf-intrinsic-params-20261005.tar.gz.013.csv), [v-btf-intrinsic-params-20261005.tar.gz.014.csv](v-btf-intrinsic-params-20261005.tar.gz.014.csv), [v-btf-intrinsic-params-20261005.tar.gz.015.csv](v-btf-intrinsic-params-20261005.tar.gz.015.csv), [v-btf-intrinsic-params-20261005.tar.gz.016.csv](v-btf-intrinsic-params-20261005.tar.gz.016.csv), [v-btf-intrinsic-params-20261005.tar.gz.017.csv](v-btf-intrinsic-params-20261005.tar.gz.017.csv), [v-btf-intrinsic-params-20261005.tar.gz.018.csv](v-btf-intrinsic-params-20261005.tar.gz.018.csv), [v-btf-intrinsic-params-20261005.tar.gz.019.csv](v-btf-intrinsic-params-20261005.tar.gz.019.csv), [v-btf-intrinsic-params-20261005.tar.gz.020.csv](v-btf-intrinsic-params-20261005.tar.gz.020.csv), [v-btf-intrinsic-params-20261005.tar.gz.021.csv](v-btf-intrinsic-params-20261005.tar.gz.021.csv), [v-btf-intrinsic-params-20261005.tar.gz.022.csv](v-btf-intrinsic-params-20261005.tar.gz.022.csv), [v-btf-intrinsic-params-20261005.tar.gz.023.csv](v-btf-intrinsic-params-20261005.tar.gz.023.csv), [v-btf-intrinsic-params-20261005.tar.gz.024.csv](v-btf-intrinsic-params-20261005.tar.gz.024.csv), [v-btf-intrinsic-params-20261005.tar.gz.025.csv](v-btf-intrinsic-params-20261005.tar.gz.025.csv), [v-btf-intrinsic-params-20261005.tar.gz.026.csv](v-btf-intrinsic-params-20261005.tar.gz.026.csv), [v-btf-intrinsic-params-20261005.tar.gz.027.csv](v-btf-intrinsic-params-20261005.tar.gz.027.csv), [v-btf-intrinsic-params-20261005.tar.gz.028.csv](v-btf-intrinsic-params-20261005.tar.gz.028.csv), [v-btf-intrinsic-params-20261005.tar.gz.029.csv](v-btf-intrinsic-params-20261005.tar.gz.029.csv), [v-btf-intrinsic-params-20261005.tar.gz.030.csv](v-btf-intrinsic-params-20261005.tar.gz.030.csv), [v-btf-intrinsic-params-20261005.tar.gz.031.csv](v-btf-intrinsic-params-20261005.tar.gz.031.csv), [v-btf-intrinsic-params-20261005.tar.gz.032.csv](v-btf-intrinsic-params-20261005.tar.gz.032.csv), [v-btf-intrinsic-params-20261005.tar.gz.033.csv](v-btf-intrinsic-params-20261005.tar.gz.033.csv), [v-btf-intrinsic-params-20261005.tar.gz.034.csv](v-btf-intrinsic-params-20261005.tar.gz.034.csv), [v-btf-intrinsic-params-20261005.tar.gz.035.csv](v-btf-intrinsic-params-20261005.tar.gz.035.csv), [v-btf-intrinsic-params-20261005.tar.gz.036.csv](v-btf-intrinsic-params-20261005.tar.gz.036.csv), [v-btf-intrinsic-params-20261005.tar.gz.037.csv](v-btf-intrinsic-params-20261005.tar.gz.037.csv), [v-btf-intrinsic-params-20261005.tar.gz.038.csv](v-btf-intrinsic-params-20261005.tar.gz.038.csv), [v-btf-intrinsic-params-20261005.tar.gz.039.csv](v-btf-intrinsic-params-20261005.tar.gz.039.csv), [v-btf-intrinsic-params-20261005.tar.gz.040.csv](v-btf-intrinsic-params-20261005.tar.gz.040.csv), [v-btf-intrinsic-params-20261005.tar.gz.041.csv](v-btf-intrinsic-params-20261005.tar.gz.041.csv), [v-btf-intrinsic-params-20261005.tar.gz.042.csv](v-btf-intrinsic-params-20261005.tar.gz.042.csv), [v-btf-intrinsic-params-20261005.tar.gz.043.csv](v-btf-intrinsic-params-20261005.tar.gz.043.csv), [v-btf-intrinsic-params-20261005.tar.gz.044.csv](v-btf-intrinsic-params-20261005.tar.gz.044.csv), [v-btf-intrinsic-params-20261005.tar.gz.045.csv](v-btf-intrinsic-params-20261005.tar.gz.045.csv), [v-btf-intrinsic-params-20261005.tar.gz.046.csv](v-btf-intrinsic-params-20261005.tar.gz.046.csv), [v-btf-intrinsic-params-20261005.tar.gz.047.csv](v-btf-intrinsic-params-20261005.tar.gz.047.csv), [v-btf-intrinsic-params-20261005.tar.gz.048.csv](v-btf-intrinsic-params-20261005.tar.gz.048.csv), [v-btf-intrinsic-params-20261005.tar.gz.049.csv](v-btf-intrinsic-params-20261005.tar.gz.049.csv), [v-btf-intrinsic-params-20261005.tar.gz.050.csv](v-btf-intrinsic-params-20261005.tar.gz.050.csv), [v-btf-intrinsic-params-20261005.tar.gz.051.csv](v-btf-intrinsic-params-20261005.tar.gz.051.csv), [v-btf-intrinsic-params-20261005.tar.gz.052.csv](v-btf-intrinsic-params-20261005.tar.gz.052.csv), [v-btf-intrinsic-params-20261005.tar.gz.053.csv](v-btf-intrinsic-params-20261005.tar.gz.053.csv), [v-btf-intrinsic-params-20261005.tar.gz.054.csv](v-btf-intrinsic-params-20261005.tar.gz.054.csv), [v-btf-intrinsic-params-20261005.tar.gz.055.csv](v-btf-intrinsic-params-20261005.tar.gz.055.csv), [v-btf-intrinsic-params-20261005.tar.gz.056.csv](v-btf-intrinsic-params-20261005.tar.gz.056.csv), [v-btf-intrinsic-params-20261005.tar.gz.057.csv](v-btf-intrinsic-params-20261005.tar.gz.057.csv).
