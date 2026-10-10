# sc-read-alternatives-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-read-alternatives-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/READ-ALTERNATIVES-20261010.md](../../../experiments/sc-static-calls/READ-ALTERNATIVES-20261010.md):

> Key data.
> Raw: `results/sc-read-alternatives-20261010.tar.gz` (canonical query,
> existing-control reports, C++ query source, commands, build/check logs).
> Canonical IR/BTF were read from `/workspaces/canonical/20261006-2d3e88d9f/`.

Recorded command/input/tool observations:

- `sc-read-alternatives-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-read-alternatives-20261010/csv-whitespace.log`: +existing_compiler_control,mismatch,,0,2,1,True,,,pass
- `sc-read-alternatives-20261010/build-final.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-read-alternatives-20261010/build.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-read-alternatives-20261010/canonical-command.json`: elapsed_seconds=34.59754836279899
- `sc-read-alternatives-20261010/object_copy_prototype_fixture-discovery.json`: unattributed_writes[0].reason=opaque_indirect_memory_effect
- `sc-read-alternatives-20261010/object_copy_prototype_fixture-final.json`: unattributed_writes[0].reason=opaque_indirect_memory_effect

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-read-alternatives-20261010.tar.gz.001.csv](sc-read-alternatives-20261010.tar.gz.001.csv).
