# proto-native-dispatch-skew-20261010

Recorded 2026-10-10 from `results/proto-native-dispatch-skew-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 2,998,272 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/dispatch/native-dispatch-skew/README.md](../../../experiments/proto/archive/dispatch/native-dispatch-skew/README.md):

> **Data/raw:** samples.csv (4,848 rows), inputs.csv
> (1,536), permutations.csv (303), results.csv
> (48), warmup.csv (24), dispatch.csv (24),
> sharing.csv (24), skew.csv (12),
> frequency.csv (24), functions.csv (21),
> execution.csv (one): **762,685 bytes** collectively below
> 1 MB. Each `timed` hex pair names a source record 0–255 in both distributions.
> Raw: results/proto-native-dispatch-skew-20261010/,
> **2,823,587 bytes in 52 compressed files**, including used sources/commands,
> objects/loader, complete KVM serial/archive, all five permutations/trial,
> result values, linked code and symbol data. Derived uncompressed files retire
> only after analysis/extracts are pushed; compressed evidence remains. The
> canonical image stays in place. Only this native fixture uses the existing
> KVM transport; its ELF carrier argument is ignored. One small run, no
> whole-image batch, product or kernel edits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-native-dispatch-skew-20261010/parameters.json.gz`: counts[0]=0
- `proto-native-dispatch-skew-20261010/parameters.json.gz`: counts[1]=15
- `proto-native-dispatch-skew-20261010/parameters.json.gz`: counts[2]=112
- `proto-native-dispatch-skew-20261010/parameters.json.gz`: target_counts.hot0[7]=4
- `proto-native-dispatch-skew-20261010:artifact-counts`: regular_files=52
- `proto-native-dispatch-skew-20261010:artifact-counts`: member_bytes=2823587

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 52 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-native-dispatch-skew-20261010.001.csv](proto-native-dispatch-skew-20261010.001.csv), [proto-native-dispatch-skew-20261010.002.csv](proto-native-dispatch-skew-20261010.002.csv), [proto-native-dispatch-skew-20261010.003.csv](proto-native-dispatch-skew-20261010.003.csv), [proto-native-dispatch-skew-20261010.004.csv](proto-native-dispatch-skew-20261010.004.csv), [proto-native-dispatch-skew-20261010.005.csv](proto-native-dispatch-skew-20261010.005.csv), [proto-native-dispatch-skew-20261010.006.csv](proto-native-dispatch-skew-20261010.006.csv), [proto-native-dispatch-skew-20261010.007.csv](proto-native-dispatch-skew-20261010.007.csv), [proto-native-dispatch-skew-20261010.008.csv](proto-native-dispatch-skew-20261010.008.csv), [proto-native-dispatch-skew-20261010.009.csv](proto-native-dispatch-skew-20261010.009.csv), [proto-native-dispatch-skew-20261010.010.csv](proto-native-dispatch-skew-20261010.010.csv).
