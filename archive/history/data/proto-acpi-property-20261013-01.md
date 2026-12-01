# proto-acpi-property-20261013-01

Recorded 2026-10-10 from `results/proto-acpi-property-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/acpi-property-verified-steps/analysis.md](../../../experiments/proto/archive/loops/acpi-property-verified-steps/analysis.md):

> `results/proto-acpi-property-20261013-01/` fails before KVM because the initial
> C++ layout check incorrectly expects 56 bytes for `acpi_device_data`. The source
> record is 48 bytes. The successful check validates that record (pointer 0,
> list 8), properties 40 (list 0, package 24), object union 24 and list node 16.
> Original native execution retains the real `strcmp` call; observed/split forms
> inline its actual canonical body. Neither source body requires assembly or an
> external service. Attempts.

Recorded command/input/tool observations:

- `proto-acpi-property-20261013-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-acpi-property-20261013-01/source-layout-reduction.log.gz`: LLVM ERROR: Missing complete fixture layout
- `proto-acpi-property-20261013-01/selection.json.gz`: per_function.own_body_verdict=rejected
- `proto-acpi-property-20261013-01/shape-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "/workspaces/repository/results/proto-acpi-property-20261013-01/work/sources/acpi-property-verified-steps/shape.cpp", "-o", "/workspaces/repository/results/proto-acpi-property-20261013-01/work/shape"], "rc": 0}
- `proto-acpi-property-20261013-01/shape-build.log.gz`: In file included from /workspaces/repository/results/proto-acpi-property-20261013-01/work/sources/acpi-property-verified-steps/shape.cpp:3:
- `proto-acpi-property-20261013-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/acpi-property-verified-steps/run.py", line 35, in main
- `proto-acpi-property-20261013-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/acpi-property-verified-steps/run.py", line 10, in command
- `proto-acpi-property-20261013-01/failure.log.gz`: RuntimeError: source-layout-reduction: LLVM ERROR: Missing complete fixture layout

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-acpi-property-20261013-01.001.csv](proto-acpi-property-20261013-01.001.csv).
