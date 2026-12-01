# u-bitmap-cpu-regressions-20261012.tar.gz

Recorded 2026-10-10 from `results/u-bitmap-cpu-regressions-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/bitmap-cpu-regressions-20261012.md](../../archive/experiments/u-imports/bitmap-cpu-regressions-20261012.md):

> Raw: `results/u-bitmap-cpu-regressions-20261012/`, compressed exact source,
> frozen relative compiler dependencies, both products, real linked callees,
> all 28 full verifier logs and both execution guests.
> 55-row extract. WK alone accepts
> full-image movement; `235356Z` began before this new cursor-mask patch.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-bitmap-cpu-regressions-20261012/regression-readback.json.gz`: [0].after.verdict=rejected
- `u-bitmap-cpu-regressions-20261012/regression-readback.json.gz`: [2].after.verdict=rejected
- `u-bitmap-cpu-regressions-20261012/extraction-retirement.json.gz`: initial_error=Could not open input file: No such file or directory
- `u-bitmap-cpu-regressions-20261012/verdicts.json.gz`: [0].own_admitted=false
- `u-bitmap-cpu-regressions-20261012/verdicts.json.gz`: [1].own_admitted=true
- `u-bitmap-cpu-regressions-20261012/regression-readback.json.gz`: [15].before.verdict=admitted
- `u-bitmap-cpu-regressions-20261012/regression-readback.json.gz`: [15].after.admitted=false
- `u-bitmap-cpu-regressions-20261012/regression-readback.json.gz`: [15].after.verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 795 regular files and read 200 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-bitmap-cpu-regressions-20261012.tar.gz.001.csv](u-bitmap-cpu-regressions-20261012.tar.gz.001.csv).
