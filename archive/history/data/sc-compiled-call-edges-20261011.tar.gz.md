# sc-compiled-call-edges-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-compiled-call-edges-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/COMPILED-CALL-EDGES-20261011.md](../../archive/experiments/sc-static-calls/COMPILED-CALL-EDGES-20261011.md):

> Evidence: CSV, raw
> `results/sc-compiled-call-edges-20261011.tar.gz` (`selected.json`, selected
> object/unit, source snapshots, compiler controls and diagnostic logs).
> LLVM/clang 18.1.3; only the saved caller object was scanned, no whole-image
> round was launched. Failed initial control and LLVM diagnostic are retained;
> the corrected library-simplifier probe leaves this dynamic source call unchanged.

Recorded command/input/tool observations:

- `sc-compiled-call-edges-20261011/selected.log`: "compiler": "Ubuntu clang version 18.1.3 (1ubuntu1)"

Observed results (source statements, including failed attempts):

- `sc-compiled-call-edges-20261011/controls-first.log`: test_bad_elf_and_wrong_architecture_are_failures (__main__.CompiledCalls.test_bad_elf_and_wrong_architecture_are_failures) ... ok
- `sc-compiled-call-edges-20261011/controls-first.log`: test_changed_object_replaces_late_edges_but_keeps_source (__main__.CompiledCalls.test_changed_object_replaces_late_edges_but_keeps_source) ... FAIL
- `sc-compiled-call-edges-20261011/controls-first.log`: test_duplicate_or_missing_scan_rows_fail_before_publication (__main__.CompiledCalls.test_duplicate_or_missing_scan_rows_fail_before_publication) ... ok
- `sc-compiled-call-edges-20261011/owned-blobs.json`: archive/experiments/sc-static-calls/STATUS.md=e5954c1a3910af4195ed2e83c33dfe61b1a06470
- `sc-compiled-call-edges-20261011/selected.json`: admitted=null
- `sc-compiled-call-edges-20261011/selected.log`: "admitted": null,

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 38 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-compiled-call-edges-20261011/objects.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-compiled-call-edges-20261011.tar.gz.001.csv](sc-compiled-call-edges-20261011.tar.gz.001.csv).
