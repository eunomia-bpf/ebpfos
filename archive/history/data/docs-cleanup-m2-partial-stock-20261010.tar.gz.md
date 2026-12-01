# docs-cleanup-m2-partial-stock-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-m2-partial-stock-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw WK rows/graph/KVM logs:`results/wk-20261009T212020Z`; M2 join.
> Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261009T212020Z --out results/m2-wk-joined-212020-20261010 --publish`.
> Previous reports and
> historical fixture results
> are excluded. IDIOMS.md is frozen. Switching
> remains obligations only; P10/VIEWS/model extensions are deferred under the
> current phase.
>
> Wording preservation and saved-join rendering checks.
>
>
> ## CORE and STATUS before completed WK 001808 join

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-STATUS.md`: | libbpf_failure | 9,491 | unresolved_symbol: 9,473; elf_section: 18 |
- `original-STATUS.md`: | types | 2,168 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,168 |
- `original-STATUS.md`: **Stock own-body admitted 2,829/20,965 (13.49%);
- `original-STATUS.md`: | Own-body admitted / closure-complete | 2829 / 2602 |
- `original-STATUS.md`: | Auxiliary measured / compiled / admitted | 355 / 224 / 11 |
- `checks.json`: source_admitted=2829
- `docs-cleanup-m2-partial-stock-20261010.tar.gz:artifact-counts`: regular_files=5
- `docs-cleanup-m2-partial-stock-20261010.tar.gz:artifact-counts`: member_bytes=49377

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-m2-partial-stock-20261010.tar.gz.001.csv](docs-cleanup-m2-partial-stock-20261010.tar.gz.001.csv).
