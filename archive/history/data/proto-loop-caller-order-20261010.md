# proto-loop-caller-order-20261010

Recorded 2026-10-10 from `results/proto-loop-caller-order-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 4,206,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-caller-order/README.md](../../../experiments/proto/archive/loops/loop-caller-order/README.md):

> **Data/raw:** results.csv (32 rows), sharing.csv
> (16), order.csv (24), samples.csv (3,232),
> inputs.csv (2,048), admission.csv (two) and
> functions.csv (19): **700,591 bytes** total, each below 1 MB.
> Raw: **3,990,756 bytes**
> in 68 compressed files, including sources/commands, IR, objects, loader,
> complete KVM serial/archive, stock logs, native/JIT disassembly and timings.
> Build files remain until analysis and extracts are pushed; compressed
> execution evidence remains thereafter. Canonical inputs were read in place.
> One small KVM run; no whole-image batch or product edits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-loop-caller-order-20261010/audit.json.gz`: timings[0].total_states=2410
- `proto-loop-caller-order-20261010/audit.json.gz`: timings[1].total_states=2413
- `proto-loop-caller-order-20261010/audit.json.gz`: timings[2].total_states=2410
- `proto-loop-caller-order-20261010/results.json.gz`: verification.shared.statistics[0].total_states=2413
- `proto-loop-caller-order-20261010:artifact-counts`: regular_files=68
- `proto-loop-caller-order-20261010:artifact-counts`: member_bytes=3990756

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 68 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-loop-caller-order-20261010.001.csv](proto-loop-caller-order-20261010.001.csv), [proto-loop-caller-order-20261010.002.csv](proto-loop-caller-order-20261010.002.csv), [proto-loop-caller-order-20261010.003.csv](proto-loop-caller-order-20261010.003.csv), [proto-loop-caller-order-20261010.004.csv](proto-loop-caller-order-20261010.004.csv), [proto-loop-caller-order-20261010.005.csv](proto-loop-caller-order-20261010.005.csv), [proto-loop-caller-order-20261010.006.csv](proto-loop-caller-order-20261010.006.csv).
