# proto-continuation-caller-local-output-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-caller-local-output-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-caller-local-output/analysis.md](../../../experiments/proto/archive/loops/continuation-caller-local-output/analysis.md):

> Raw `results/proto-continuation-caller-local-output-20261012-01/` retains an
> incomplete runner setup: controller source was absent; no build or KVM.
> Its scratch also retains the inspected `kstrtoull` closure, never compiled or run.
> Attempt 02 rejects the reader's missing C `struct` tag. Attempt 03 rejects a
> fixed source allocation because ABI cloning inserted a new first block;
> LLVM's `isStaticAlloca()` classification was therefore unsuitable at that
> stage. The revised prototype checks fixed scalar size and excludes allocation
> inside loops. Attempt 04 emits valid IR but BPF assembly rejects the global
> `license` sharing its section name. Renaming the symbol to `parser_license`
> repairs emission. No guest runs in attempts 01–04. Attempt 05 completes both
> KVM guests and extraction. Attempts cites every raw directory.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-continuation-caller-local-output-20261012-01/failure.log.gz`: Setup failed before build or KVM: control.cpp had not yet been written; run.py freezing sources raised FileNotFoundError. Only two source files were frozen. Scoped source.bc had been extracted during source inspection.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-caller-local-output-20261012-01.tar.gz.001.csv](proto-continuation-caller-local-output-20261012-01.tar.gz.001.csv).
