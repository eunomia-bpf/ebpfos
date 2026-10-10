# p-asm-lifter-20261003.tar.gz

Recorded 2026-10-10 from `results/p-asm-lifter-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 1,449,308,160 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Against the 958-form matching-image table, four forms are accepted: one `BSR32rr`, two `BSR64rr`, and one `BSF32rr`. These are the former exact-text scan forms. The old and new tables differ only at those four IDs (278, 279, 690, 861); all were already ready. The 32 native differential fixtures passed on 100,000 seeded inputs each, including the scan forms. The latest paired 999-function KVM set remains **250 compiled / 80 stock admitted** on both arms; this table step releases no additional preflight function (+0/+0 expected). Raw paired evidence: `results/p-asm-lifter-20261003/full/`; MC probe and table checks: `.build/p-asm-lifter-20261003/`.

Recorded command/input/tool observations:

- `p-asm-lifter-20261003/mul64-full/work/1045/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-asm-lifter-20261003/mul64-full/work/1045/optimized.bc -o /workspaces/repository/results/p-asm-lifter-20261003/mul64-full/objects/1045.o
- `p-asm-lifter-20261003/mul64-full/work/1045/codegen-unoptimized.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-asm-lifter-20261003/mul64-full/work/1045/inline.bc -o /workspaces/repository/results/p-asm-lifter-20261003/mul64-full/objects/1045.o
- `p-asm-lifter-20261003/mul64-full/work/450/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-asm-lifter-20261003/mul64-full/work/450/optimized.bc -o /workspaces/repository/results/p-asm-lifter-20261003/mul64-full/objects/450.o

Observed results (source statements, including failed attempts):

- `p-asm-lifter-20261003/mc-table-full/run.log`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/results/u-busybox-cmpxchg8-20261003/candidate/inputs.json'
- `p-asm-lifter-20261003/mul64-full/work/1045/codegen-unoptimized-asm.log`: <inline asm>:2:2: error: invalid register/token name
- `p-asm-lifter-20261003/xadd-btf-run.log`: guest=1 verified=6
- `p-asm-lifter-20261003/xadd-btf-run.log`: total=81 bpf=81 verified=6
- `p-asm-lifter-20261003.tar.gz:artifact-counts`: member_bytes=4271785877
- `p-asm-lifter-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=209
- `p-asm-lifter-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8934

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 89,805 regular files and read 79,759 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-asm-lifter-20261003/xadd-full/unlifted-opcodes.tsv: 11 rows disagree with the table header
- p-asm-lifter-20261003/memory-mov-full/unlifted-opcodes.tsv: 11 rows disagree with the table header
- p-asm-lifter-20261003/memory-flag-full/unlifted-opcodes.tsv: 11 rows disagree with the table header
- p-asm-lifter-20261003/residue/residue.tsv: 15 rows disagree with the table header
- p-asm-lifter-20261003/residue/form-probe.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-asm-lifter-20261003/residue/current-unlifted-opcodes.tsv: 13 rows disagree with the table header
- p-asm-lifter-20261003/residue/unlifted-opcodes.tsv: 13 rows disagree with the table header

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-asm-lifter-20261003.tar.gz.001.csv](p-asm-lifter-20261003.tar.gz.001.csv), [p-asm-lifter-20261003.tar.gz.002.csv](p-asm-lifter-20261003.tar.gz.002.csv), [p-asm-lifter-20261003.tar.gz.003.csv](p-asm-lifter-20261003.tar.gz.003.csv), [p-asm-lifter-20261003.tar.gz.004.csv](p-asm-lifter-20261003.tar.gz.004.csv), [p-asm-lifter-20261003.tar.gz.005.csv](p-asm-lifter-20261003.tar.gz.005.csv), [p-asm-lifter-20261003.tar.gz.006.csv](p-asm-lifter-20261003.tar.gz.006.csv), [p-asm-lifter-20261003.tar.gz.007.csv](p-asm-lifter-20261003.tar.gz.007.csv), [p-asm-lifter-20261003.tar.gz.008.csv](p-asm-lifter-20261003.tar.gz.008.csv), [p-asm-lifter-20261003.tar.gz.009.csv](p-asm-lifter-20261003.tar.gz.009.csv), [p-asm-lifter-20261003.tar.gz.010.csv](p-asm-lifter-20261003.tar.gz.010.csv), [p-asm-lifter-20261003.tar.gz.011.csv](p-asm-lifter-20261003.tar.gz.011.csv), [p-asm-lifter-20261003.tar.gz.012.csv](p-asm-lifter-20261003.tar.gz.012.csv), [p-asm-lifter-20261003.tar.gz.013.csv](p-asm-lifter-20261003.tar.gz.013.csv), [p-asm-lifter-20261003.tar.gz.014.csv](p-asm-lifter-20261003.tar.gz.014.csv), [p-asm-lifter-20261003.tar.gz.015.csv](p-asm-lifter-20261003.tar.gz.015.csv), [p-asm-lifter-20261003.tar.gz.016.csv](p-asm-lifter-20261003.tar.gz.016.csv), [p-asm-lifter-20261003.tar.gz.017.csv](p-asm-lifter-20261003.tar.gz.017.csv), [p-asm-lifter-20261003.tar.gz.018.csv](p-asm-lifter-20261003.tar.gz.018.csv), [p-asm-lifter-20261003.tar.gz.019.csv](p-asm-lifter-20261003.tar.gz.019.csv), [p-asm-lifter-20261003.tar.gz.020.csv](p-asm-lifter-20261003.tar.gz.020.csv), [p-asm-lifter-20261003.tar.gz.021.csv](p-asm-lifter-20261003.tar.gz.021.csv), [p-asm-lifter-20261003.tar.gz.022.csv](p-asm-lifter-20261003.tar.gz.022.csv), [p-asm-lifter-20261003.tar.gz.023.csv](p-asm-lifter-20261003.tar.gz.023.csv), [p-asm-lifter-20261003.tar.gz.024.csv](p-asm-lifter-20261003.tar.gz.024.csv), [p-asm-lifter-20261003.tar.gz.025.csv](p-asm-lifter-20261003.tar.gz.025.csv).
