# rt-hrtimer-selection-20261014-01

Recorded 2026-10-10 from `results/rt-hrtimer-selection-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/hrtimer-group-analysis.md](../../archive/experiments/rt-component-runtime/hrtimer-group-analysis.md):

> Raw `results/rt-hrtimer-selection-20261014-01/` retains focused selections,
> actual WK records and BTF declarations. An initial declaration-preparation
> command applies the BPF closure audit before lifting the helper's two original
> bit scans and refuses an unlifted instruction. Original-ABI audit mode retains
> that x86 assembly while emitting declarations; actual later BPF compilation
> still must lower it and emit the complete closure. No emitted-byte repair or
> assembly deletion is used.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-hrtimer-selection-20261014-01/types.log.gz`: LLVM ERROR: closure has an unlifted instruction
- `rt-hrtimer-selection-20261014-01/latest-wk-selected.json.gz`: [0].admitted=true
- `rt-hrtimer-selection-20261014-01/latest-wk-selected.json.gz`: [0].own_body_verdict=admitted
- `rt-hrtimer-selection-20261014-01/latest-wk-selected.json.gz`: [1].admitted=true
- `rt-hrtimer-selection-20261014-01/latest-wk-selected.json.gz`: [2].admitted=true
- `rt-hrtimer-selection-20261014-01/latest-wk-selected.json.gz`: [2].own_body_verdict=admitted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-hrtimer-selection-20261014-01.001.csv](rt-hrtimer-selection-20261014-01.001.csv).
