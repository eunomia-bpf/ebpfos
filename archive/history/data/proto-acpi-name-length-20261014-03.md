# proto-acpi-name-length-20261014-03

Recorded 2026-10-10 from `results/proto-acpi-name-length-20261014-03`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto acpi name length 20261014 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-acpi-name-length-20261014-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-acpi-name-length-20261014-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-name-length-20261014-03/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-acpi-name-length-20261014-03/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-acpi-name-length-20261014-03/compiled/control.log.gz`: libbpf: prog 'name_entry': BPF program load failed: -EACCES
- `proto-acpi-name-length-20261014-03/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-acpi-name-length-20261014-03/work/snapshot/experiments/proto/archive/loops/acpi-name-length-verified-steps/control.cpp", "/workspaces/repository/results/proto-acpi-name-length-20261014-03/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-acpi-name-length-20261014-03/work/control"], "rc": 0}
- `proto-acpi-name-length-20261014-03/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-acpi-name-length-20261014-03/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-acpi-name-length-20261014-03/compiled/16-verifier.log.gz`: processed 753 insns (limit 1000000) max_states_per_insn 0 total_states 49 peak_states 49 mark_read 0
- `proto-acpi-name-length-20261014-03/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-acpi-name-length-20261014-03/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-acpi-name-length-20261014-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-name-length-20261014-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-name-length-20261014-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-name-length-20261014-03/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-acpi-name-length-20261014-03.001.csv](proto-acpi-name-length-20261014-03.001.csv).
