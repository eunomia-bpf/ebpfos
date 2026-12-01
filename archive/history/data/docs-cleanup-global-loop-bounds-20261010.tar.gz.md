# docs-cleanup-global-loop-bounds-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-global-loop-bounds-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/global-loop-bounds/README.md](../../../experiments/proto/archive/loops/global-loop-bounds/README.md):

> Compressed raw (~8.3 MiB):
> exact sources, optimized IR, objects/symbols/disassembly, loader builds, both
> KVM serial/archive sets, original/statistics verifier logs, every native comparison,
> summaries. Canonical image/library read in place; no IR/BTF/image copy or batch.
> Full report/reproduction.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: **Result:** Four objects loaded; each matched 2,048 native C++ oracle cases in KVM, 8,192 total. Counts cover 0–63 and large raw values whose low bits cover the same range, crossed with sixteen seeds including wraparound values. The harness also checks that input count/seed remain unchanged. Rejected objects were not executed.
- `original-report.md`: Initial level-one logs filled their 32 MiB buffers for both rejects: `load_rc=-28` (`ENOSPC`), despite retained tails showing the 1,000,001-instruction limit. Only these two objects were re-loaded in a second stock KVM guest with `BPF_LOG_STATS` (level 4), a 1 MiB log and identical object bytes. Both returned `-7` (`E2BIG`), explicitly reporting the same processed count and states. Original buffer failures remain in raw evidence. Logging changed; program/verifier budgets did not.
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: **Question:** Does a caller's masked or constant count bound help the stock verifier when the loop is in a separately verified global function?
- `current-report.md`: context; source-bounded globals pass. Guard/mask controls differ for out-of-range
- `docs-cleanup-global-loop-bounds-20261010.tar.gz:artifact-counts`: regular_files=6
- `docs-cleanup-global-loop-bounds-20261010.tar.gz:artifact-counts`: member_bytes=19508

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-global-loop-bounds-20261010.tar.gz.001.csv](docs-cleanup-global-loop-bounds-20261010.tar.gz.001.csv).
