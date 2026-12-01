# sc-helper-graph-20261013

Recorded 2026-10-10 from `results/sc-helper-graph-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/HELPER-GRAPH-20261013.md](../../archive/experiments/sc-static-calls/HELPER-GRAPH-20261013.md):

> Missing/malformed contracts, wrong helper, arguments, return width, writable
> calls and operand bundles remain open. This step adds no helper emitter,
> native entry or KOperation. The existing selected-kernel body matcher supplies
> the contract; xattr/wait target sets still need their complete writer effects.
> Raw: `results/sc-helper-graph-20261013/` (compressed); key data.
> The prior-misclassification failure and executable-name setup failure remain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-helper-graph-20261013/before-run.log.gz`: before-controls: /workspaces/repository/.build/sc-helper-graph-20261013/before/tools/componentizer/indirect_calls/test_callback_values.cpp:794: void checkStockHelperReadControls(const char *, const char *, const char *): Assertion `recorded==!expected' failed.
- `sc-helper-graph-20261013/inventory-executable-setup-failure.json.gz`: failure=FileNotFoundError; the build emits the executable after-units without a shared-library suffix
- `sc-helper-graph-20261013/after-run.log.gz`: {"kind":"lowered_memory_control","mode":"data-write","pass":true,"scoped_callback_write":false,"unknown_writes":false}
- `sc-helper-graph-20261013/after-run.log.gz`: {"kind":"lowered_memory_control","mode":"data-read","pass":true,"scoped_callback_write":false,"unknown_writes":false}
- `sc-helper-graph-20261013/after-run.log.gz`: {"kind":"lowered_memory_control","mode":"callback-write","pass":true,"scoped_callback_write":true,"unknown_writes":false}
- `sc-helper-graph-20261013/after-final-run.log.gz`: Redirected private registration inputs retained; public inputs stay open; reduced actual positions preserved: pass
- `sc-helper-graph-20261013/after-final-run.log.gz`: Immutable array without BTF VAR: native element contract, both dispatch targets, source loads/comparisons and owners retained; mutable/erased inputs refused: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 161 regular files and read 85 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-helper-graph-20261013.001.csv](sc-helper-graph-20261013.001.csv).
