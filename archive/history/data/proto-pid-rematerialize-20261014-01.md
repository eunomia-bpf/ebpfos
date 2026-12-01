# proto-pid-rematerialize-20261014-01

Recorded 2026-10-10 from `results/proto-pid-rematerialize-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto pid rematerialize 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-pid-rematerialize-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-pid-rematerialize-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-pid-rematerialize-20261014-01/ir-1.log.gz`: !39 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-pid-rematerialize-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-pid-rematerialize-20261014-01/compiled/control.log.gz`: libbpf: prog 'pid_lookup_entry': BPF program load failed: -EINVAL
- `proto-pid-rematerialize-20261014-01/landed-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-pid-rematerialize-20261014-01/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-pid-rematerialize-20261014-01/work/source.bc", "-o", "/workspaces/repository/results/proto-pid-rematerialize-20261014-01/work/lowered.bc"], "rc": 0}
- `proto-pid-rematerialize-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-pid-rematerialize-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-pid-rematerialize-20261014-01/compiled/2-verifier.log.gz`: processed 1765 insns (limit 1000000) max_states_per_insn 4 total_states 81 peak_states 67 mark_read 0
- `proto-pid-rematerialize-20261014-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-pid-rematerialize-20261014-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 92 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-pid-rematerialize-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-pid-rematerialize-20261014-01.001.csv](proto-pid-rematerialize-20261014-01.001.csv).
