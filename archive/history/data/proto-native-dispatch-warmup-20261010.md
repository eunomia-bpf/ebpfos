# proto-native-dispatch-warmup-20261010

Recorded 2026-10-10 from `results/proto-native-dispatch-warmup-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 2,793,472 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/dispatch/native-dispatch-warmup/README.md](../../../experiments/proto/archive/dispatch/native-dispatch-warmup/README.md):

> **Data/raw:** results.csv (24 rows), warmup.csv
> (12), dispatch.csv (12), sharing.csv (12),
> contrasts.csv (six), samples.csv (2,424),
> functions.csv (21), inputs.csv (768),
> permutations.csv (303), execution.csv
> (one): **439,912 bytes** total, collectively below 1 MB. Hex pairs in
> `timed` name source records 0–255 in the count's input table.
> Raw: **2,630,008 bytes**
> in 52 compressed files: used sources/commands, native objects/loader,
> complete KVM serial/archive, all five permutations/trial, result values,
> ELF/symbol data and native disassembly. Only this fixture uses the KVM
> transport; its native ELF carrier argument is ignored by the runner.
> Uncompressed derived files remain until analysis/extracts are pushed;
> compressed evidence remains thereafter. Canonical image stays in place.
> One small KVM run; no whole-image batch, product or kernel edits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-native-dispatch-warmup-20261010/parameters.json.gz`: counts[0]=0
- `proto-native-dispatch-warmup-20261010/parameters.json.gz`: counts[1]=15
- `proto-native-dispatch-warmup-20261010/parameters.json.gz`: counts[2]=112
- `proto-native-dispatch-warmup-20261010:artifact-counts`: regular_files=52
- `proto-native-dispatch-warmup-20261010:artifact-counts`: member_bytes=2630008

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 52 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-native-dispatch-warmup-20261010.001.csv](proto-native-dispatch-warmup-20261010.001.csv), [proto-native-dispatch-warmup-20261010.002.csv](proto-native-dispatch-warmup-20261010.002.csv), [proto-native-dispatch-warmup-20261010.003.csv](proto-native-dispatch-warmup-20261010.003.csv), [proto-native-dispatch-warmup-20261010.004.csv](proto-native-dispatch-warmup-20261010.004.csv), [proto-native-dispatch-warmup-20261010.005.csv](proto-native-dispatch-warmup-20261010.005.csv).
