# sc-stock-cpu-publish-20261013

Recorded 2026-10-10 from `results/sc-stock-cpu-publish-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/STOCK-CPU-PUBLISHED-20261013.md](../../archive/experiments/sc-static-calls/STOCK-CPU-PUBLISHED-20261013.md):

> The C++ native-set pass now emits the helper and its source effect marker;
> discovery, WK and M2 already consume it. The native-set table records this
> exact helper choice. No new KOperation or native-set entry is added.
> Earlier execution/CSV remains a primitive check,
> with zero original admissions; it does not establish an original closure.
> Raw: `results/sc-stock-cpu-publish-20261013/` (compressed); CSV.
> Initial Python plugin-name lookup failure and unchanged-byte rename remain in raw.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-stock-cpu-publish-20261013/python-types-shadowing-refusal.log.gz`: ImportError: dynamic module does not define module export function (PyInit_types)
- `sc-stock-cpu-publish-20261013/matcher-controls.log.gz`: exact PASS
- `sc-stock-cpu-publish-20261013/matcher-controls.log.gz`: equivalent_spelling PASS
- `sc-stock-cpu-publish-20261013/matcher-controls.log.gz`: other_symbol PASS
- `sc-stock-cpu-publish-20261013/parent-publication.json.gz`: content_sha256.tools/componentizer/btf_type_pass.cpp=52c582c7191276ada451949cb8480cb320c7d51f1734b1fd00485aec907ccb87
- `sc-stock-cpu-publish-20261013/retained-source-matches.json.gz`: [0].verdict=pass
- `sc-stock-cpu-publish-20261013/retained-source-matches.json.gz`: [1].verdict=pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-stock-cpu-publish-20261013.001.csv](sc-stock-cpu-publish-20261013.001.csv).
