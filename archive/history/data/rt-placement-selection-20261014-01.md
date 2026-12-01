# rt-placement-selection-20261014-01

Recorded 2026-10-10 from `results/rt-placement-selection-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/placement-group-analysis.md](../../archive/experiments/rt-component-runtime/placement-group-analysis.md):

> Raw `results/rt-placement-selection-20261014-01/` inspects four candidates and
> retains their selected source/native IR and prior WK rows. `entity_lag` exposes
> an optimized four-argument interface projected from its source record argument;
> it is outside this three-member group. No projected ABI is guessed or called.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-placement-selection-20261014-01/complete-selected.json.gz`: [0].failed_subprogram=null
- `rt-placement-selection-20261014-01/complete-selected.json.gz`: [1].failed_subprogram=null
- `rt-placement-selection-20261014-01/open-selected.json.gz`: [0].admitted=false
- `rt-placement-selection-20261014-01/open-selected.json.gz`: [0].own_body_verdict=not_checked
- `rt-placement-selection-20261014-01/open-selected.json.gz`: [1].admitted=false
- `rt-placement-selection-20261014-01/complete-selected.json.gz`: [3].subprogram_verdicts[5].subprogram=6
- `rt-placement-selection-20261014-01/complete-selected.json.gz`: [3].subprogram_verdicts[5].verdict=admitted
- `rt-placement-selection-20261014-01/complete-selected.json.gz`: [3].verdict_cache_key=d44c88d0bae0bf0d8e0a11c4c31ffd28a6ed57be7c7289bf2a1ca2628c6325b0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-placement-selection-20261014-01.001.csv](rt-placement-selection-20261014-01.001.csv).
