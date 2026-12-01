# docs-cleanup-wk-checkpoint-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-wk-checkpoint-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-whole-kernel-rounds.md](../../../docs/history/2026-10-10-wk-whole-kernel-rounds.md):

> **Open:** missing bodies/bindings/open edges; all-eBPF execution; single-rule whole-image timing. Completed diagnostics. P9 cache: 70 tests pass; compilation complete, load preparation active. Timing follows with compilation/preparation/verdict/audit phases. Compressed rebuildable cache uses host scratch; raw stays on shared disk. Two-function KVM: cold 1.864s, warm 0.009s (bounded). 12 unchanged load preparations: 1.584s; identical ELF; zero compiler/KVM calls (bounded). WK is the sole full-run owner.
>
> Full report and rounds. Preservation audit.
>
>
> ## Raw-row cluster recovery report before condensation

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). 58 losses require typed CPU/context storage (U); one exceeds BPF stack (U). Eight formerly admitted/five formerly closed now fail compilation; stock admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).
- `original-report.md`: | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
- `original-report.md`: Last completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). No per-rule attribution. All-eBPF boot/BusyBox untested.
- `original-report.md`: Early stock checkpoint: **115/512 selected originals own-body admitted** in 248.930s; six gained/nine lost versus `212020` in this cohort (six own CPU-offset rejections; three unmeasured). 494 raw verdicts reusable; 18 saturated 8-MiB logs stay uncached. Full admission/closure delta remains pending. [Rows, cause clusters and blocker rank](../../results/wk-early-stock-20261010T0144/summary.json.gz).
- `references.txt`: docs/implementation.md:18:`experiments/wk-whole-kernel/STATUS.md`): functions admitted on their own
- `docs-cleanup-wk-checkpoint-report-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-wk-checkpoint-report-20261010.tar.gz:artifact-counts`: member_bytes=9916

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-wk-checkpoint-report-20261010.tar.gz.001.csv](docs-cleanup-wk-checkpoint-report-20261010.tar.gz.001.csv).
