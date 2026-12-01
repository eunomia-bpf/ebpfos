# proto-btf-file-dispatch-20261015-01.tar.gz

Recorded 2026-10-10 from `results/proto-btf-file-dispatch-20261015-01.tar.gz`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/dispatch/btf-checked-file-dispatch/README.md](../../../experiments/proto/archive/dispatch/btf-checked-file-dispatch/README.md):

> Short analysis, measurements,
> all comparisons, source sites,
> entry shapes, attempts.
> Raw: `results/proto-btf-file-dispatch-20261015-01/` through `-10/`, compressed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-btf-file-dispatch-20261015-01/module-build.log.gz`: probe.c:14:75: error: ‘lookup_address’ redeclared as different kind of symbol
- `proto-btf-file-dispatch-20261015-01/module-build.log.gz`: /workspaces/repository/kernel/include/linux/module.h:132:49: error: redefinition of ‘__inittest’
- `proto-btf-file-dispatch-20261015-01/module-build.log.gz`: /workspaces/repository/kernel/include/linux/module.h:134:13: error: redefinition of ‘init_module’
- `proto-btf-file-dispatch-20261015-01/failure.log.gz`: make[2]: *** [/workspaces/repository/kernel/Makefile:2165: .] Error 2
- `proto-btf-file-dispatch-20261015-01/failure.log.gz`: make[1]: *** [/workspaces/repository/kernel/Makefile:248: __sub-make] Error 2
- `proto-btf-file-dispatch-20261015-01/failure.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-btf-file-dispatch-20261015-01.tar.gz.001.csv](proto-btf-file-dispatch-20261015-01.tar.gz.001.csv).
