# proto-migration-prefix-reentry-20261011-01

Recorded 2026-10-10 from `results/proto-migration-prefix-reentry-20261011-01`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto migration prefix reentry 20261011 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-migration-prefix-reentry-20261011-01/component-build.log.gz`: /workspaces/repository/experiments/proto/archive/runtime/migration-prefix-reentry/component.c:3:10: fatal error: 'bpf/bpf_helpers.h' file not found
- `proto-migration-prefix-reentry-20261011-01/failure.log.gz`: RuntimeError: component-build: /workspaces/repository/experiments/proto/archive/runtime/migration-prefix-reentry/component.c:3:10: fatal error: 'bpf/bpf_helpers.h' file not found
- `proto-migration-prefix-reentry-20261011-01/component-build.log.gz`: 1 error generated.
- `proto-migration-prefix-reentry-20261011-01/failure.log.gz`: raise RuntimeError(name + ': ' + result.stderr.decode(errors='replace')[-3000:])
- `proto-migration-prefix-reentry-20261011-01/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-migration-prefix-reentry-20261011-01.001.csv](proto-migration-prefix-reentry-20261011-01.001.csv).
