# proto-compiled-entry-drain-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-compiled-entry-drain-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/compiled-entry-drain/analysis.md](../../../experiments/proto/archive/runtime/compiled-entry-drain/analysis.md):

> Earlier raw `results/proto-compiled-entry-drain-20261011-01/` stopped at a
> carrier build error: `GATE_CALL` already names an x86 descriptor enumerator.
> Attempt `-02/` stopped at one reference missed by the rename. Neither ran
> BPF admission or KVM. Commands, failures and source snapshots remain compressed.
> A host controller syntax/format check recorded in `-02/` passed before the
> third full attempt, which built and ran both guests successfully.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-compiled-entry-drain-20261011-01/module-build.log.gz`: abi.h:7:23: error: redeclaration of enumerator ‘GATE_CALL’
- `proto-compiled-entry-drain-20261011-01/failure.log.gz`: RuntimeError: module-build: In file included from probe.c:12:
- `proto-compiled-entry-drain-20261011-01/module-build.log.gz`: make[3]: *** [/workspaces/repository/results/proto-compiled-entry-drain-20261011-01/work/source/scripts/Makefile.build:289: probe.o] Error 1
- `proto-compiled-entry-drain-20261011-01/module-build.log.gz`: make[2]: *** [/workspaces/repository/results/proto-compiled-entry-drain-20261011-01/work/source/Makefile:2165: .] Error 2
- `proto-compiled-entry-drain-20261011-01/failure.log.gz`: make[2]: *** [/workspaces/repository/results/proto-compiled-entry-drain-20261011-01/work/source/Makefile:2165: .] Error 2
- `proto-compiled-entry-drain-20261011-01/failure.log.gz`: make[1]: *** [/workspaces/repository/results/proto-compiled-entry-drain-20261011-01/work/source/Makefile:248: __sub-make] Error 2
- `proto-compiled-entry-drain-20261011-01/failure.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-compiled-entry-drain-20261011-01.tar.gz.001.csv](proto-compiled-entry-drain-20261011-01.tar.gz.001.csv).
