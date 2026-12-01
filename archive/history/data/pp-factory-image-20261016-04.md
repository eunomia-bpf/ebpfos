# pp-factory-image-20261016-04

Recorded 2026-10-10 from `results/pp-factory-image-20261016-04`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/factory-analysis.md](../../archive/experiments/pp-process-versions/factory-analysis.md):

> The focused image at `results/pp-factory-image-20261016-04/` appends the new
> diagnostic owner to the retained native aggregate. All 74,648 original BTF records
> survive in the seed; final linking changes four DATASEC locations and no original
> non-DATASEC record. All 272 shared BPF objects and write tables remain identical;
> 11 bitcode files and every native entry address change during rebasing. This
> re-emits the prepared ready set while reusing the retained Linux aggregate;
> there is no whole-image batch. No kernel-submodule, verifier, JIT or budget change. Tools:
> Clang/LLVM 18.1.3 (native owner/BPF), GCC 13.3 (worker), QEMU 8.2.2 and retained
> Linux 7.1.8 #6. Raw output keeps sources, commands, binaries and verifier logs.
> `factory_report.py` reproduces 18 tables.
> Image types, rebase,
> reuse, attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-factory-image-20261016-04/image/linux-zoffset-symbols.log.gz`: 00000000003381d0 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 61 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-factory-image-20261016-04.001.csv](pp-factory-image-20261016-04.001.csv).
