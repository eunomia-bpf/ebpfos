# rt-fair-selection-20261014-01

Recorded 2026-10-10 from `results/rt-fair-selection-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/fair-group-analysis.md](../../archive/experiments/rt-component-runtime/fair-group-analysis.md):

> Raw `results/rt-fair-selection-20261014-01/` retains selected units, WK
> records, BTF layout diagnostics and host tests. The diagnostic model helper
> initially failed to compile because LLVM's JSON object needed an explicit
> copy into a JSON value; its corrected output identifies the link mismatch.
> The initial helper source and a replayed failing syntax-check log are retained.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-fair-selection-20261014-01/diagnostic-model-initial-build-replay.log.gz`: results/rt-fair-selection-20261014-01/diagnostic-model-initial.cpp:3:262: error: no viable conversion from 'llvm::json::Object' to 'const Json' (aka 'const llvm::json::Value')
- `rt-fair-selection-20261014-01/btf-model-test.cpp-fixture-correction.json.gz`: reason=Review found Clang omitted unused complete pointees; original three nominal controls all had only forward declarations. Retain a backing object and assert actual complete target sizes 4 and 24.
- `rt-fair-selection-20261014-01/latest-wk-selected.json.gz`: [0].admitted=true
- `rt-fair-selection-20261014-01/latest-wk-selected.json.gz`: [0].own_body_verdict=admitted
- `rt-fair-selection-20261014-01/latest-wk-selected.json.gz`: [2].own_body_verdict=admitted
- `rt-fair-selection-20261014-01/diagnostic-model-initial-build-replay.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-fair-selection-20261014-01.001.csv](rt-fair-selection-20261014-01.001.csv).
