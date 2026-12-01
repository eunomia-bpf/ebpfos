# proto-dumpable-scalar-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-dumpable-scalar-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/dumpable-scalar-retry-steps/README.md](../../../experiments/proto/archive/loops/dumpable-scalar-retry-steps/README.md):

> Compressed raw: `results/proto-dumpable-scalar-20261014-preflight/` and `results/proto-dumpable-scalar-20261014-01/`. The first build/KVM pair passes. The initial report selected a literal `define void` prefix and missed LLVM's `dso_local`; its source/failure note are retained. Correcting only that selector completes the report without compiler or guest changes. Canonical IR/BTF/images are reused in place; raw is compressed and temporary work removed. No whole-image batch runs.

Recorded command/input/tool observations:

- `proto-dumpable-scalar-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-dumpable-scalar-20261014-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-dumpable-scalar-20261014-01/ir-16.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-dumpable-scalar-20261014-01/report.log.gz`: {"compiled_comparisons": 3024, "coverage": {"compiled_q16_events": 34020, "compiled_q16_pending": 216, "compiled_q16_pending_max": 1, "compiled_q1_events": 34020, "compiled_q1_pending": 5724, "compiled_q1_pending_max": 30, "native_attempts": 6912, "native_backedges": 5724, "native_cases_with_pending": 432, "native_events": 34020, "native_failed_observation_already_has_requested_bits": 1590, "native_failed_observation_changes_only_low_bits": 2088, "native_failed_observation_changes_upper_bits": 4176, "native_final_upper_bits_differ_from_initial": 324, "native_first_attempt_successes": 108, "native_first_retry_success_without_cut": 10
- `proto-dumpable-scalar-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-dumpable-scalar-20261014-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-dumpable-scalar-20261014-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-dumpable-scalar-20261014-01/ir-16.log.gz`: !51 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-dumpable-scalar-20261014-01/existing-machine-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/results/proto-dumpable-scalar-20261014-01/work/assembly.so", "-passes=p-x86-lower", "/workspaces/repository/results/proto-dumpable-scalar-20261014-01/work/scope.bc", "-o", "/workspaces/repository/results/proto-dumpable-scalar-20261014-01/work/machine.bc"], "rc": 0}
- `proto-dumpable-scalar-20261014-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-dumpable-scalar-20261014-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 89 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-dumpable-scalar-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-dumpable-scalar-20261014-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-dumpable-scalar-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-dumpable-scalar-20261014-01/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-dumpable-scalar-20261014-01.tar.gz.001.csv](proto-dumpable-scalar-20261014-01.tar.gz.001.csv).
