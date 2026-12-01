# proto-perf-period-20261014-04.tar.gz

Recorded 2026-10-10 from `results/proto-perf-period-20261014-04.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/perf-period-verified-steps/analysis.md](../../../experiments/proto/archive/loops/perf-period-verified-steps/analysis.md):

> `results/proto-perf-period-20261014-04/` contains the first executed pair. Both real four-vCPU KVM guests return zero. Native runs 1,332 original configured bodies with their actual unlocked x86 instruction. Ptrace stages whole-word counter and period-field changes before the instruction and reads all 512 final input words; 10,098 exchange-site checks establish that the entry store has already happened and is not repeated. The observed native clone agrees with that original on result/full input and with the independent arithmetic/event model. It executes the actual source instruction rather than emulating it. Finite staged interleavings are tested; simultaneous writers and live perf locking are not.

Recorded command/input/tool observations:

- `proto-perf-period-20261014-04/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-perf-period-20261014-04/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-perf-period-20261014-04/ir-16.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-perf-period-20261014-04/report.log.gz`: {"compiled_comparisons": 2664, "coverage": {"31_failure_nonnegative_cases": 108, "compiled_q16_events": 73638, "compiled_q16_pending": 324, "compiled_q16_pending_max": 1, "compiled_q1_events": 73638, "compiled_q1_pending": 9126, "compiled_q1_pending_max": 31, "failed_attempts_nonzero_quotient": 8367, "failed_negative_exit_cases": 270, "initial_negative_cases": 360, "native_attempts": 10098, "native_edges": 9126, "native_events": 73638, "native_ordinary_reads": 2664, "native_originals": 1332, "native_source_writes": 2034, "native_staged_writes": 28188, "native_successful_exchanges": 702, "native_volatile_reads": 1332, "nonzero_result
- `proto-perf-period-20261014-04/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-perf-period-20261014-04/existing-bindings.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/results/proto-perf-period-20261014-04/work/kop-bindings.so", "-passes=ebpfos-koperation-bindings", "/workspaces/repository/results/proto-perf-period-20261014-04/work/scope.bc", "-o", "/workspaces/repository/results/proto-perf-period-20261014-04/work/bound.bc"], "rc": 0}
- `proto-perf-period-20261014-04/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-perf-period-20261014-04/work/sources/perf-period-verified-steps/control.cpp", "/workspaces/repository/results/proto-perf-period-20261014-04/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-perf-period-20261014-04/work/control"], "rc": 0}
- `proto-perf-period-20261014-04/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-perf-period-20261014-04/existing-machine-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/results/proto-perf-period-20261014-04/work/assembly.so", "-passes=p-x86-lower", "/workspaces/repository/results/proto-perf-period-20261014-04/work/bound.bc", "-o", "/workspaces/repository/results/proto-perf-period-20261014-04/work/machine.bc"], "rc": 0}
- `proto-perf-period-20261014-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-perf-period-20261014-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 90 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-perf-period-20261014-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-perf-period-20261014-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-perf-period-20261014-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-perf-period-20261014-04/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-perf-period-20261014-04.tar.gz.001.csv](proto-perf-period-20261014-04.tar.gz.001.csv).
