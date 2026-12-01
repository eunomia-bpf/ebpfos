# u-loop-group-20261014

Recorded 2026-10-10 from `results/u-loop-group-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/source-return-storage-20261014/analysis.md](../../archive/experiments/u-imports/source-return-storage-20261014/analysis.md):

> The next seven current loop rejections were inspected at their source cache
> inputs. They consist of scheduler retry, red-black ancestry, contended atomic
> updates, sequence-counter retries and a linked mount walk. These inputs do
> not provide a finite bound that the current compiler can use. No cutoff or
> finite helper count is invented, and no new seven-loop KVM result is claimed.
> Their source/recipe extract is retained under `results/u-loop-group-20261014/`;
> all seven obligations record the inspection scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-loop-group-20261014/rows.json.gz`: [0].failed_subprogram=schedule
- `u-loop-group-20261014/rows.json.gz`: [0].own_body_evidence.verdict=rejected
- `u-loop-group-20261014/rows.json.gz`: [0].admitted=false
- `u-loop-group-20261014/rows.json.gz`: [0].loaded_global_bodies_not_admitted[0]=do_no_restart_syscall
- `u-loop-group-20261014/rows.json.gz`: [6].subprogram_verdicts[0].subprogram=1
- `u-loop-group-20261014/rows.json.gz`: [6].subprogram_verdicts[0].verdict=rejected
- `u-loop-group-20261014/rows.json.gz`: [6].verdict_cache_key=2c43a7e52bbfb49833f149d4cfff398d67ff740a3e127848a01090228a390bf3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-loop-group-20261014.001.csv](u-loop-group-20261014.001.csv).
