# u-live-loop-values-20261013.tar.gz

Recorded 2026-10-10 from `results/u-live-loop-values-20261013.tar.gz`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/live-loop-values-20261013.md](../../archive/experiments/u-imports/live-loop-values-20261013.md):

> Extract,
> runner. Compressed raw:
> `results/u-live-loop-values-20261013/`. No whole-image compilation/admission
> batch, new KOperation, kernel change or annotation. Manual annotations remain
> one, with zero added.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-live-loop-values-20261013/live-values-native-execute.log.gz`: RESULT,0,0,1393753992385309920,18364758544493064720
- `u-live-loop-values-20261013/live-values-native-execute.log.gz`: RESULT,1,0,1393753992385309920,18364758544493064720
- `u-live-loop-values-20261013/live-values-native-execute.log.gz`: RESULT,2,0,1393753992385309920,18364758544493064720
- `u-live-loop-values-20261013/live-values-bpf-after-execute.log.gz`: RESULT,2045,4294967295,1393753992385309920,18364758544493064720
- `u-live-loop-values-20261013/live-values-bpf-after-execute.log.gz`: RESULT,2046,87,1393753992385309920,18364758544493064720
- `u-live-loop-values-20261013/live-values-bpf-after-execute.log.gz`: RESULT,2047,0,1393753992385309920,18364758544493064720

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 157 regular files and read 134 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-live-loop-values-20261013.tar.gz.001.csv](u-live-loop-values-20261013.tar.gz.001.csv), [u-live-loop-values-20261013.tar.gz.002.csv](u-live-loop-values-20261013.tar.gz.002.csv).
