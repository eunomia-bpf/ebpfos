# rt-layout-migration-20261012-01

Recorded 2026-10-10 from `results/rt-layout-migration-20261012-01`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt layout migration 20261012 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-layout-migration-20261012-01/build-append-layout.log.gz`: /workspaces/repository/tools/componentizer/migrate/append_layout.cpp:33:59: error: cannot use 'throw' with exceptions disabled
- `rt-layout-migration-20261012-01/build-append-layout.log.gz`: /workspaces/repository/tools/componentizer/migrate/append_layout.cpp:39:5: error: cannot use 'throw' with exceptions disabled
- `rt-layout-migration-20261012-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-layout-migration-20261012-01/failure.log.gz`: /workspaces/repository/tools/componentizer/migrate/append_layout.cpp:109:12: error: cannot use 'throw' with exceptions disabled
- `rt-layout-migration-20261012-01/failure.log.gz`: 109 |   if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*module,output);
- `rt-layout-migration-20261012-01/failure.log.gz`: /workspaces/repository/tools/componentizer/migrate/append_layout.cpp:31:2: error: cannot use 'try' with exceptions disabled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 69 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-layout-migration-20261012-01.001.csv](rt-layout-migration-20261012-01.001.csv).
