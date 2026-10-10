# v-seq-cursor-regression-20261009.tar.gz

Recorded 2026-10-10 from `results/v-seq-cursor-regression-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 25,280,512 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Second cursor regression raw: `results/v-seq-cursor-regression-20261009.tar.gz`
> (exact WK recipe, baseline failure and repaired object; existing `480d7d97` rule).
> Uses the same differential evidence and compiler retained in the cursor-member archive.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-seq-cursor-regression-20261009/graph.tsv`: rows=7
- `v-seq-cursor-regression-20261009/graph.tsv`: counts.kind.compiled_direct=7
- `v-seq-cursor-regression-20261009/wk-identity.json`: compiler.loop-counts.so=e79f5ef1a95ba64c45f82095db1ef1e1d6559cdb837b98838714b6952880c056
- `v-seq-cursor-regression-20261009.tar.gz:artifact-counts`: regular_files=30
- `v-seq-cursor-regression-20261009.tar.gz:artifact-counts`: member_bytes=57134808
- `v-seq-cursor-regression-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-seq-cursor-regression-20261009.tar.gz.001.csv](v-seq-cursor-regression-20261009.tar.gz.001.csv).
