# proto-utf16-character-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-utf16-character-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/utf16-character-source-bounds/README.md](../../../experiments/proto/archive/loops/utf16-character-source-bounds/README.md):

> Analysis, measurements, bounds,
> audit, coverage, cases.
> Compressed raw: `results/proto-utf16-character-20261014-preflight/`,
> `-preflight-02/`, `-01/`, `-02/`. Canonical IR/BTF/images are reused in place.

Recorded command/input/tool observations:

- `proto-utf16-character-20261014-preflight/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-utf16-character-20261014-preflight/shape-build.log.gz`: /workspaces/repository/results/proto-utf16-character-20261014-preflight/work/sources/utf16-character-source-bounds/shape.cpp:88:616: error: no viable conversion from 'Twine' to 'StringRef'
- `proto-utf16-character-20261014-preflight/failure.log.gz`: RuntimeError: shape-build:                                                                                                                                                                                                                                                                                                                                                                                                                                                                      ^~~~~~~~~~~~~~
- `proto-utf16-character-20261014-preflight/shape-build.log.gz`: /workspaces/repository/results/proto-utf16-character-20261014-preflight/work/sources/utf16-character-source-bounds/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-utf16-character-20261014-preflight/shape-build.log.gz`: 1 warning and 1 error generated.
- `proto-utf16-character-20261014-preflight/failure.log.gz`: 1 warning and 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 12 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-utf16-character-20261014-preflight.tar.gz.001.csv](proto-utf16-character-20261014-preflight.tar.gz.001.csv).
