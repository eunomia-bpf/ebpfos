# sc-cpu-read-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-cpu-read-effects-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

This completed host source-effect archive preserves paired canonical queries for CPU register reads and descriptor-table loads. The C++ rule removes false memory-writer summaries from control-register reads while retaining descriptor source reads, CPU table-address publication obligations, adjacent writes and unresolved changed-address forms. Other assembly/call observations remain unchanged. WK admission and a KVM differential remain pending; no callback target set is closed. The published [analysis](../../archive/experiments/sc-static-calls/cpu-read-effects.md) and [CSV](../../archive/experiments/sc-static-calls/cpu-read-effects-20261010.csv) name the explicit key-table fields and agree with archived key.csv. That resolves the earlier heading-recognition hold; positional observations and the failed initial include-path build remain intact.

Recorded command/input/tool observations:

- `sc-cpu-read-effects-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-cpu-read-effects-20261010/probe-build-before-first.log`: /workspaces/repository/results/sc-cpu-read-effects-20261010/baseline-control.h:5:10: fatal error: '/workspaces/repository/tools/componentizer/indirect_calls/llvm/MC/MCSectionELF.h' file not found
- `sc-cpu-read-effects-20261010/controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-cpu-read-effects-20261010/plugin-build.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-cpu-read-effects-20261010/probe-build-before-first.log`: In file included from /workspaces/repository/results/sc-cpu-read-effects-20261010/baseline-pass.cpp:6:
- `sc-cpu-read-effects-20261010/probe-build-before-first.log`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Earlier reader classification (resolved by the named experiment CSV):

- sc-cpu-read-effects-20261010/key.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-cpu-read-effects-20261010.tar.gz.001.csv](sc-cpu-read-effects-20261010.tar.gz.001.csv).
