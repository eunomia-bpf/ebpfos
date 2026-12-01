# docs-cleanup-v-public-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-public-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: public results,
> chained tables,
> nested tables,
> scalar ABI,
> packed tables,
> private returns,
> packed diagnostic,
> frozen reads.
> Full table/failures/exclusions/evidence descriptions.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Inline bound public aggregate-result calls; retain exported definitions/prototypes and source-write attribution | Pending WK; from 36 recorded call-result compiler failures. Focused `bpf_mkobj_ops` / `make_bad_inode` now emit 174 slots each; `adjust_scalar_min_max_vals` still fails on wide multiply/aggregate intrinsics | 4,096 separate native/eBPF KVM pairs, zero differences across six words, nested public returns and volatile writes; scalar containing global admitted, 38 processed instructions. 18 host eligibility/effect cases and 1,024 native pairs pass |
- `original-report.md`: | Fold chained addresses and dense homogeneous integer record tables using the complete modular byte offset | Pending WK; two recorded offset failures. `base64_encode` / `HUF_selectDecoder` lose nine/four loads; bodies grow 132→1,068 / 27→458 slots. Targeted stock admission confirms the decoder body; base64 execution remains untested | Original `HUF_selectDecoder`: 4,096 separate native/eBPF KVM pairs, zero differences, all 16 rows and both returns; independent global success, 7,330 processed instructions. Generic control: 4,096 matching pairs, three globals admitted. 1,290 new host cases/eight exclusions pass |
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `checks.json`: rule_table_row_count_unchanged=true
- `docs-cleanup-v-public-report-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-v-public-report-20261010.tar.gz:artifact-counts`: member_bytes=10231

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-v-public-report-20261010.tar.gz.001.csv](docs-cleanup-v-public-report-20261010.tar.gz.001.csv).
