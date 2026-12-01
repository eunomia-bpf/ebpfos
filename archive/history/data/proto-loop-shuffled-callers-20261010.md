# proto-loop-shuffled-callers-20261010

Recorded 2026-10-10 from `results/proto-loop-shuffled-callers-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 5,812,224 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-shuffled-callers/README.md](../../../experiments/proto/archive/loops/loop-shuffled-callers/README.md):

> **Data/raw:** results.csv (48 rows), sharing.csv
> (24), order.csv (108), inputs.csv (1,536),
> admission.csv (two) and functions.csv (19).
> All timing samples are split into zero,
> 15-step and 112-step CSVs (1,616
> rows each). Timed permutations and warmup distinctness counts are in
> zero, 15-step and
> 112-step CSVs (101 rows each). Each pair of hex
> digits in `timed` names a source record 0–255 in blocked inputs.csv.
> All twelve CSVs total **776,407 bytes**, collectively below 1 MB.
> Raw: **5,592,578 bytes**
> in 69 compressed files, including all five permutations per trial, result
> values, used/final extraction sources, commands, IR, objects, loader, complete
> KVM serial/archive, stock logs and native/JIT code. Build files remain until
> analysis/extracts are pushed; compressed raw remains thereafter. Canonical
> inputs stayed in place. One small KVM run; no whole-image batch/product edits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-loop-shuffled-callers-20261010/audit.json.gz`: timings[0].total_states=2410
- `proto-loop-shuffled-callers-20261010/audit.json.gz`: timings[1].total_states=2413
- `proto-loop-shuffled-callers-20261010/audit.json.gz`: timings[2].total_states=2410
- `proto-loop-shuffled-callers-20261010/results.json.gz`: verification.shared.statistics[0].total_states=2413
- `proto-loop-shuffled-callers-20261010:artifact-counts`: regular_files=69
- `proto-loop-shuffled-callers-20261010:artifact-counts`: member_bytes=5592578

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 69 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-loop-shuffled-callers-20261010.001.csv](proto-loop-shuffled-callers-20261010.001.csv), [proto-loop-shuffled-callers-20261010.002.csv](proto-loop-shuffled-callers-20261010.002.csv), [proto-loop-shuffled-callers-20261010.003.csv](proto-loop-shuffled-callers-20261010.003.csv), [proto-loop-shuffled-callers-20261010.004.csv](proto-loop-shuffled-callers-20261010.004.csv), [proto-loop-shuffled-callers-20261010.005.csv](proto-loop-shuffled-callers-20261010.005.csv), [proto-loop-shuffled-callers-20261010.006.csv](proto-loop-shuffled-callers-20261010.006.csv), [proto-loop-shuffled-callers-20261010.007.csv](proto-loop-shuffled-callers-20261010.007.csv), [proto-loop-shuffled-callers-20261010.008.csv](proto-loop-shuffled-callers-20261010.008.csv), [proto-loop-shuffled-callers-20261010.009.csv](proto-loop-shuffled-callers-20261010.009.csv), [proto-loop-shuffled-callers-20261010.010.csv](proto-loop-shuffled-callers-20261010.010.csv).
