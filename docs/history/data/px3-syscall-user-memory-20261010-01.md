# px3-syscall-user-memory-20261010-01

Recorded 2026-10-10 from `results/px3-syscall-user-memory-20261010-01`. Run date 2026-10-10 (name); lane PX3; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/syscall-user-memory/README.md](../../../experiments/proto/syscall-user-memory/README.md):

> Passing compressed console/verifier/compiler/disassembly logs and summary;
> initial options-initializer warning;
> completed cases with printk-corrupted serial archive.
> Runner suppresses console chatter/checks archive integrity. Image read in place;
> no canonical IR/BTF/image copy; scratch removed/raw compressed; no whole-image batch.
> Full record and command.
> Prefix lesson;
> residency lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-syscall-user-memory-20261010-01/build.log.gz`: /workspaces/repository/experiments/proto/syscall-user-memory/control.cpp:21:2: error: missing field 'object_name' initializer [-Werror,-Wmissing-field-initializers]
- `px3-syscall-user-memory-20261010-01/build.log.gz`: 1 error generated.

The extract contains 99 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-syscall-user-memory-20261010-01.001.csv](px3-syscall-user-memory-20261010-01.001.csv).
