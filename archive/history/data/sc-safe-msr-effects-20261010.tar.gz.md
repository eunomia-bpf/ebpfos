# sc-safe-msr-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-safe-msr-effects-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 991,232 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/safe-msr-effects.md](../../archive/experiments/sc-static-calls/safe-msr-effects.md):

> Raw: `results/sc-safe-msr-effects-20261010/`, retained as
> `results/sc-safe-msr-effects-20261010.tar.gz` (paired effects, existing MC
> control logs, product build log, frozen sources, C++ probe and `check.py`).
> Key data; execution and WK acceptance pending.

Recorded command/input/tool observations:

- `sc-safe-msr-effects-20261010/product-build-command.txt`: sh tools/componentizer/static_calls/build.sh results/sc-safe-msr-effects-20261010/static-calls.so

Observed results (source statements, including failed attempts):

- `sc-safe-msr-effects-20261010/native-handlers.txt`: pr_warn("unchecked MSR access error: WRMSR to 0x%x (tried to write 0x%08x%08x) at rIP: 0x%lx (%pS)\n",
- `sc-safe-msr-effects-20261010/native-handlers.txt`: pr_warn("unchecked MSR access error: RDMSR from 0x%x at rIP: 0x%lx (%pS)\n",
- `sc-safe-msr-effects-20261010/product-build.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-safe-msr-effects-20261010.tar.gz:artifact-counts`: regular_files=74
- `sc-safe-msr-effects-20261010.tar.gz:artifact-counts`: member_bytes=3102193
- `sc-safe-msr-effects-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 74 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-safe-msr-effects-20261010.tar.gz.001.csv](sc-safe-msr-effects-20261010.tar.gz.001.csv).
