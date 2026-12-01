# sc-cpu-read-effects-20261010

Recorded 2026-10-10 from `results/sc-cpu-read-effects-20261010`. Run date 2026-10-10 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

This host-only paired C++ source-effect query reads canonical IR/BTF in place for setup_arch, scheduler/switch paths, clock readers/watchdog/setup and folio_mark_dirty. Its controls check CPU-instruction memory footprints and per-CPU operands while refusing changed/indexed forms; existing callback discovery/lowering controls also pass. The first baseline build failed because orchestration rewrote an LLVM include path; corrected paired outputs and the original failure remain in the CSV. No discover(), full image compiler batch, stock verifier run or KVM execution is claimed, so these source-effect results establish no admission gain.

Recorded command/input/tool observations:

- `sc-cpu-read-effects-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-cpu-read-effects-20261010/probe-build-before-first.log`: /workspaces/repository/results/sc-cpu-read-effects-20261010/baseline-control.h:5:10: fatal error: '/workspaces/repository/tools/componentizer/indirect_calls/llvm/MC/MCSectionELF.h' file not found
- `sc-cpu-read-effects-20261010/probe-build-before-first.log`: In file included from /workspaces/repository/results/sc-cpu-read-effects-20261010/baseline-pass.cpp:6:
- `sc-cpu-read-effects-20261010/probe-build-before-first.log`: 1 error generated.
- `sc-cpu-read-effects-20261010/controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-cpu-read-effects-20261010/plugin-build.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 27 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-cpu-read-effects-20261010.001.csv](sc-cpu-read-effects-20261010.001.csv).
