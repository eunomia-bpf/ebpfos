# proto-acpi-argument-steps-20261014-06.tar.gz

Recorded 2026-10-10 from `results/proto-acpi-argument-steps-20261014-06.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/acpi-argument-verified-steps/README.md](../../../experiments/proto/archive/loops/acpi-argument-verified-steps/README.md):

> ```sh
> python3 experiments/proto/archive/loops/acpi-argument-verified-steps/extract.py --raw results/proto-acpi-argument-steps-20261014-02 --compiled-raw results/proto-acpi-argument-steps-20261014-04 --fused-raw results/proto-acpi-argument-steps-20261014-06
> ```

Recorded command/input/tool observations:

- `proto-acpi-argument-steps-20261014-06/ir-17.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-argument-steps-20261014-06/ir-17.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-acpi-argument-steps-20261014-06/ir-65.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-acpi-argument-steps-20261014-06/report-preflight-note.txt.gz`: A controls-only report invocation omitted --fused-raw while current sources already contained bounded loops. It stopped at the expected shape.cpp source mismatch before auditing or extracting CSVs. The final audit must specify both control and bounded raw roots; no KVM rerun is needed.
- `proto-acpi-argument-steps-20261014-06/compiled/control.log.gz`: libbpf: object '17': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-acpi-argument-steps-20261014-06/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-06/work/snapshot/experiments/proto/archive/loops/acpi-argument-verified-steps/control.cpp", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-06/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-06/work/control"], "rc": 0}
- `proto-acpi-argument-steps-20261014-06/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-06/work/snapshot/experiments/proto/archive/loops/acpi-argument-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-06/work/reader.bc"], "rc": 0}
- `proto-acpi-argument-steps-20261014-06/compiled-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-acpi-argument-steps-20261014-06/compiled-serial.log.gz`: PROTO_RESULTS_END
- `proto-acpi-argument-steps-20261014-06/compiled-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2230186 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 49 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-acpi-argument-steps-20261014-06/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-argument-steps-20261014-06/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-argument-steps-20261014-06/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-argument-steps-20261014-06/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-acpi-argument-steps-20261014-06.tar.gz.001.csv](proto-acpi-argument-steps-20261014-06.tar.gz.001.csv).
