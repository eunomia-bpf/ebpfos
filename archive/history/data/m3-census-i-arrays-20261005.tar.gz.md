# m3-census-i-arrays-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-census-i-arrays-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> The canonical image moved to `20261005-dd9ff-i-arrays`, with 1,062
> measured functions. C++ builds and complete whole-IR ownership, ops inventory,
> discovery and field publication passed against matching IR/BTF/ELF.
> All layout hash sets are unchanged; 3,362 type-name records refresh
> image-local BTF bindings, changing all 1,608 component records. This
> publishes generated product contracts for U/LK; compiler source is unchanged.
>
> ```sh
> python3 experiments/m3-components/rerun.py \
>   --run results/m3-census-i-arrays-20261005
> ```
>
> Components remain **1,608** (1,114 single-source candidates, 484 shared or
> unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
> imports remain **17,130/190**; bound tables **994** (**990** typed),
> unassigned/tied **1,633**. BusyBox assignments move
> **583/1,027→599/1,062** (+16 across measured image cohorts), with **262**
> multi-component and **463** unassigned functions. Field publication remains
> **9,740 rows**, **6,460 owner candidates**, **2,406 ambiguous**, and
> **874 without writers**. The audit matches all 1,062 measured names,
> verifies zero ambiguous rows with selected owners, and compares layout hash
> sets independently of BTF IDs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-census-i-arrays-20261005/busybox.tsv`: counts.first_failure.=1062
- `m3-census-i-arrays-20261005/busybox.tsv`: outcomes[0].first_failure=
- `m3-census-i-arrays-20261005/busybox.tsv`: rows=1062
- `m3-census-i-arrays-20261005/summary.json`: count_delta.busybox_in_one_or_more_components=16
- `m3-census-i-arrays-20261005.tar.gz:artifact-counts`: regular_files=15
- `m3-census-i-arrays-20261005.tar.gz:artifact-counts`: member_bytes=131791

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m3-census-i-arrays-20261005/discovery.log: oversized single log line bytes of text not read

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-census-i-arrays-20261005.tar.gz.001.csv](m3-census-i-arrays-20261005.tar.gz.001.csv).
