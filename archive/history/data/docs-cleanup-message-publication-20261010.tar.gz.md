# docs-cleanup-message-publication-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-message-publication-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/message-publication/README.md](../../../experiments/proto/archive/native-abi/message-publication/README.md):

> Passing separate guest consoles, verifier/kernel archives, compiler/IR/disassembly and summary;
> preliminary compiler control;
> passed native trials with shutdown-printk archive corruption.
> Final runner saves kernel logs/silences printk after measurements before export.
> Raw compressed; no canonical IR/BTF/image copies.
> Full record and kernel options.
> Compiler-selection lesson;
> x86-control lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Clang 18's direct acquire/release version failed compilation, so the executed
- `original-report.md`: failed selection (`AtomicLoad`/`AtomicStore`, return code 1). The input LLVM
- `original-report.md`: Result: independent acquire-load and release-store compiler controls both
- `references.txt`: docs/implementation.md:101:| [Message publication](../../../experiments/proto/archive/native-abi/message-publication/README.md) | Direct acquire-load/release-store fail Clang 18 BPF v3 selection. A stronger 58-instruction/299-byte component and native acquire/release show zero stale reads; deliberately reversed publication exposes 7,164/807 native/compiled stale reads. Compiler-order-only x86 controls are also clean, so they do not distinguish barrier fidelity. |
- `docs-cleanup-message-publication-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-message-publication-20261010.tar.gz:artifact-counts`: member_bytes=8348

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-message-publication-20261010.tar.gz.001.csv](docs-cleanup-message-publication-20261010.tar.gz.001.csv).
