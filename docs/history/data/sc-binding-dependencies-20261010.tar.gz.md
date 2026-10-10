# sc-binding-dependencies-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-binding-dependencies-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/BINDING-DEPENDENCIES-20261010.md](../../../experiments/sc-static-calls/BINDING-DEPENDENCIES-20261010.md):

> Raw: `results/sc-binding-dependencies-20261010.tar.gz` (`inputs.json`, paired
> selected collector/inventory outputs, `summary.json`, `analyze.py`, compiler
> control logs and frozen sources). LLVM **18.1.3**; prepared IR and canonical
> IR/BTF/images read in place. No image batch, new closure fixture or execution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-binding-dependencies-20261010/manifest.json`: selection-invocation-failure.log=f0abe233451211907908ea8472458afb4845cc8f92b8e79b5bb86093dd2f7bef
- `sc-binding-dependencies-20261010/selection-invocation-failure.log`: KeyError: 'WK_UNITS'
- `sc-binding-dependencies-20261010/context-controls.log`: PASS: observed unused-kind miss, stable unit bytes, retained changed metadata, identical full IR and BPF ELF
- `sc-binding-dependencies-20261010/control-after.log`: initializer cycles, aliases, function values, declarations, retention/debug exclusions: pass
- `sc-binding-dependencies-20261010/control-after.log`: binding values, unselected targets, binding cycles, unresolved entries and declarations: pass
- `sc-binding-dependencies-20261010/summary.json`: unresolved_counts_unchanged=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 10.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-binding-dependencies-20261010/inventory-after/functions-0.tsv: scalar small_rows[4][2] too large for a key-data record
- sc-binding-dependencies-20261010/inventory-after/functions-0.tsv: scalar small_rows[5][2] too large for a key-data record
- sc-binding-dependencies-20261010/selected.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-binding-dependencies-20261010.tar.gz.001.csv](sc-binding-dependencies-20261010.tar.gz.001.csv).
