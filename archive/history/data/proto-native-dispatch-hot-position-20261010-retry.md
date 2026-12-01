# proto-native-dispatch-hot-position-20261010-retry

Recorded 2026-10-10 from `results/proto-native-dispatch-hot-position-20261010-retry`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 2,965,504 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/dispatch/native-dispatch-hot-position/README.md](../../../experiments/proto/archive/dispatch/native-dispatch-hot-position/README.md):

> Initial diagnostic raw:
> results/proto-native-dispatch-hot-position-20261010/,
> **36,635 bytes in 23 compressed files**, including failed used sources,
> commands, compiler errors and partial native objects. Measured retry raw:
> results/proto-native-dispatch-hot-position-20261010-retry/,
> **2,792,559 bytes in 52 compressed files**, including corrected used sources,
> commands, loader/objects, complete KVM serial/archive, result values, symbol
> metadata and linked disassembly. Derived uncompressed files retire only after
> analysis/extracts are pushed; compressed evidence remains. Canonical image
> stays in place. Only this fixture uses the existing KVM transport; its native
> ELF carrier argument is ignored. One small KVM run; no whole-image batch,
> product or kernel edits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-native-dispatch-hot-position-20261010-retry/parameters.json.gz`: counts[0]=0
- `proto-native-dispatch-hot-position-20261010-retry/parameters.json.gz`: counts[1]=15
- `proto-native-dispatch-hot-position-20261010-retry/parameters.json.gz`: counts[2]=112
- `proto-native-dispatch-hot-position-20261010-retry/parameters.json.gz`: target_counts.hot7[7]=228
- `proto-native-dispatch-hot-position-20261010-retry:artifact-counts`: regular_files=52
- `proto-native-dispatch-hot-position-20261010-retry:artifact-counts`: member_bytes=2792559

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 52 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-native-dispatch-hot-position-20261010-retry.001.csv](proto-native-dispatch-hot-position-20261010-retry.001.csv), [proto-native-dispatch-hot-position-20261010-retry.002.csv](proto-native-dispatch-hot-position-20261010-retry.002.csv), [proto-native-dispatch-hot-position-20261010-retry.003.csv](proto-native-dispatch-hot-position-20261010-retry.003.csv), [proto-native-dispatch-hot-position-20261010-retry.004.csv](proto-native-dispatch-hot-position-20261010-retry.004.csv), [proto-native-dispatch-hot-position-20261010-retry.005.csv](proto-native-dispatch-hot-position-20261010-retry.005.csv), [proto-native-dispatch-hot-position-20261010-retry.006.csv](proto-native-dispatch-hot-position-20261010-retry.006.csv), [proto-native-dispatch-hot-position-20261010-retry.007.csv](proto-native-dispatch-hot-position-20261010-retry.007.csv), [proto-native-dispatch-hot-position-20261010-retry.008.csv](proto-native-dispatch-hot-position-20261010-retry.008.csv), [proto-native-dispatch-hot-position-20261010-retry.009.csv](proto-native-dispatch-hot-position-20261010-retry.009.csv), [proto-native-dispatch-hot-position-20261010-retry.010.csv](proto-native-dispatch-hot-position-20261010-retry.010.csv), [proto-native-dispatch-hot-position-20261010-retry.011.csv](proto-native-dispatch-hot-position-20261010-retry.011.csv).
