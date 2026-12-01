# proto-acpi-name-length-20261014-04.tar.gz

Recorded 2026-10-10 from `results/proto-acpi-name-length-20261014-04.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/static-helper-scratch-allocation.md](../../../docs/lessons/static-helper-scratch-allocation.md):

> The October 14 ACPI name parser/CSVs
> repeats the placement trap while repairing its negative control. Adding the
> cut form's NULL guard to the uncut fixture displaces its original eight-byte
> alloca from the physical entry; LLVM BPF codegen refuses
> `unsupported dynamic stack allocation` before KVM in
> `results/proto-acpi-name-length-20261014-04/`. Move only that original static
> object into the new entry, keeping source lifetime/address effects on their
> original path. Final `-05/` reaches the real uncut jump limit and matches432
> originals/864 compiled comparisons. Native and admitted step/group executable
> sections remain identical to the preceding passing pair; no storage encoding,
> source bound or verifier budget is changed.

Recorded command/input/tool observations:

- `proto-acpi-name-length-20261014-04/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-acpi-name-length-20261014-04/region-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-acpi-name-length-20261014-04/codegen-0.log.gz`: error: integer-parser-verified-steps:1:1: in function name_step i64 (ptr): unsupported dynamic stack allocation
- `proto-acpi-name-length-20261014-04/failure.log.gz`: RuntimeError: codegen-0: error: integer-parser-verified-steps:1:1: in function name_step i64 (ptr): unsupported dynamic stack allocation
- `proto-acpi-name-length-20261014-04/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-acpi-name-length-20261014-04/work/snapshot/experiments/proto/archive/loops/acpi-name-length-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-acpi-name-length-20261014-04/work/reader.bc"], "rc": 0}
- `proto-acpi-name-length-20261014-04/shape-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "/workspaces/repository/results/proto-acpi-name-length-20261014-04/work/snapshot/experiments/proto/archive/loops/acpi-name-length-verified-steps/shape.cpp", "-o", "/workspaces/repository/results/proto-acpi-name-length-20261014-04/work/shape"], "rc": 0}
- `proto-acpi-name-length-20261014-04/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/acpi-name-length-verified-steps/run.py", line 36, in main
- `proto-acpi-name-length-20261014-04/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/acpi-name-length-verified-steps/run.py", line 10, in command

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-acpi-name-length-20261014-04.tar.gz.001.csv](proto-acpi-name-length-20261014-04.tar.gz.001.csv).
