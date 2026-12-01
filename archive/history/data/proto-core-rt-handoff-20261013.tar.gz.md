# proto-core-rt-handoff-20261013.tar.gz

Recorded 2026-10-10 from `results/proto-core-rt-handoff-20261013.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/core-verifier-loop-cuts/handoff.md](../../../experiments/proto/archive/loops/core-verifier-loop-cuts/handoff.md):

> This host readback's compressed script and result are in
> `results/proto-core-rt-handoff-20261013/`; handoff.csv extracts
> its core and runtime observations. It reads WK's retained
> `results/wk-history/wk-20261012T212637Z.tar.gz` and RT's
> `results/proto-entry-drain-scaling-20261012-07.tar.gz`. Original prototype
> READMEs retain their actual compiler/image identities and failed attempts.
> There is no new execution claim, changed verifier budget, product change or
> whole-image batch.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-core-rt-handoff-20261013/handoff.csv.gz`: numeric.median_ns.count=24
- `proto-core-rt-handoff-20261013/handoff.csv.gz`: numeric.min_load_median_ns.count=24
- `proto-core-rt-handoff-20261013/handoff.csv.gz`: numeric.max_load_median_ns.count=24
- `proto-core-rt-handoff-20261013/readback.json.gz`: already_admitted_hrtimer_bases_first=true
- `proto-core-rt-handoff-20261013/readback.json.gz`: wk_clusters.verifier_limit: processed # insns (limit #) max_states_per_insn # total_states # peak_states # mark_read #=6

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-core-rt-handoff-20261013.tar.gz.001.csv](proto-core-rt-handoff-20261013.tar.gz.001.csv).
