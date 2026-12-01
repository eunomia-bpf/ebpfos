# pp-argument-image-20261016-03

Recorded 2026-10-10 from `results/pp-argument-image-20261016-03`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/argument-analysis.md](../../archive/experiments/pp-process-versions/argument-analysis.md):

> The native diagnostic image freezes the previously published RT service
> sources and adds only the two changed contract headers, excluding concurrent
> uncommitted RT entry changes. PP's three source collectors now retain the
> new header. The final reader uses the existing type getter, avoiding a new
> unexported dependency for module-based carriers. All74,648 old type records
> remain identical in the seed; final linking changes four old DATASEC
> coordinates. Image types,
> rebase. Actual tools remain Clang/LLVM/LLD18.1.3
> and GCC13.3; Linux7.1.8 #6 retains its2,048-subprogram and million-instruction
> limits. The memory-policy bodies, verifier rules, JIT and budgets are unchanged; no
> whole-image compiler batch runs.
> Image raw is `results/pp-argument-image-20261016-03/`; the retained RT type
> baseline is `results/rt-export-symbol-20261016-01/execution-image/vmlinux`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-argument-image-20261016-03/image/linux-zoffset-symbols.log.gz`: 0000000000336ce0 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 60 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-argument-image-20261016-03.001.csv](pp-argument-image-20261016-03.001.csv).
