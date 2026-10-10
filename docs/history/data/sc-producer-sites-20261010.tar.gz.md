# sc-producer-sites-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-producer-sites-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/PRIORITY.md](../../../experiments/sc-static-calls/PRIORITY.md):

> Raw: `results/sc-producer-sites-20261010.tar.gz` (`priority.json`,
> `rank_saved.py`, `wk-barrier-exits.json`), reading WK `110731` in place and
> CORE-110731.csv. Earlier
> 035509 ranking retains its historical graph scope.

Recorded command/input/tool observations:

- `sc-producer-sites-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-producer-sites-20261010/build-compare-failure.log`: results/sc-producer-sites-20261010/compare_ir.cpp:34:14: error: no viable overloaded '='
- `sc-producer-sites-20261010/context-comparison-failure.log`: AssertionError: ([PosixPath('/workspaces/repository/.build/sc-producer-sites-20261010/compare_ir'), PosixPath('/workspaces/repository/.build/sc-producer-sites-20261010/copy_open_fixture-before.bc'), PosixPath('/workspaces/repository/.build/sc-producer-sites-20261010/copy_open_fixture-after.bc')], 1, '')
- `sc-producer-sites-20261010/build-after.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-producer-sites-20261010/build-before.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-producer-sites-20261010/wk-barrier-exits.json`: [6].admitted=false
- `sc-producer-sites-20261010/wk-barrier-exits.json`: [7].admitted=false
- `sc-producer-sites-20261010/wk-barrier-exits.json`: [8].admitted=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 59 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-producer-sites-20261010/controls.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-producer-sites-20261010.tar.gz.001.csv](sc-producer-sites-20261010.tar.gz.001.csv).
