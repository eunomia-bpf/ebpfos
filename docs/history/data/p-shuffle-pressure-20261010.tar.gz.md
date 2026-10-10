# p-shuffle-pressure-20261010.tar.gz

Recorded 2026-10-10 from `results/p-shuffle-pressure-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Shuffle-pressure CSV cites
> `results/p-shuffle-pressure-20261010.tar.gz`
> (expanded `results/p-shuffle-pressure-20261010/`). LLVM 18.1.3, frozen WK
> `110731` backend; only SHA RORX receives backend checks. Four retained all-120
> MC reports preserve image definitions; the outlined trial adds one private
> IR helper. No stock load, differential execution or whole-image compile run.
> Constant propagation queries masks with arguments and architectural unknowns
> overdefined; it does not rewrite native branches. Raw retains failed builds,
> the erased-builder-anchor crash and corrected candidates. Latest WK `132432`
> has no admission losses. Raw also retains the CSV whitespace failure and
> LF repair (515 parsed records unchanged). Its core hubs still fail at protected MOV64/type 20
> (`sized_strscpy`, missing configured instruction binding), GS MOV64
> (`copy_from_kernel_nofault`, U), and GS MOV32 (`_prb_read_valid`, U).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-shuffle-pressure-20261010/diagnostics/schedule.log`: error: /workspaces/repository/kernel/lib/crypto/x86/sha256-avx2-asm.S:525:0: in function sha256_transform_rorx void (ptr, ptr, i64): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `p-shuffle-pressure-20261010/diagnostics/optimized.log`: error: /workspaces/repository/kernel/lib/crypto/x86/sha256-avx2-asm.S:525:0: in function sha256_transform_rorx void (ptr, ptr, i64): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `p-shuffle-pressure-20261010/diagnostics/candidate-all.json`: failure_clusters.REP MOVSB exception recovery requires its image descriptor=1
- `p-shuffle-pressure-20261010/csv-publication-check.log`: +core_hub,WK132432,sized_strscpy,assembly-requirements,0,error: unlowered x86 assembly: exception opcode=MOV64rm type=20 data=20 fixup=.text:3; recovery register state requires binding in sized_strscpy at line 1289962,results/wk-20261010T132432Z/per-function.jsonl.gz
- `p-shuffle-pressure-20261010/csv-publication-check.log`: +trial_failure,IRBuilder anchor,,segmentation_fault,1,Builder insertion point retained erased first result load; fresh builder per live result fixes it,diagnostics/erased-anchor-crash.log
- `p-shuffle-pressure-20261010/csv-publication-check.log`: +trial_failure,SmallVector capacity,,compile_failure,1,LLVM 18 rejects default inline capacity for a 648-byte record; explicit zero capacity builds,diagnostics/constant-build.log

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 873 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-shuffle-pressure-20261010.tar.gz.001.csv](p-shuffle-pressure-20261010.tar.gz.001.csv), [p-shuffle-pressure-20261010.tar.gz.002.csv](p-shuffle-pressure-20261010.tar.gz.002.csv).
