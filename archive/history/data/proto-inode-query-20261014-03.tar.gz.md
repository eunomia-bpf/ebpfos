# proto-inode-query-20261014-03.tar.gz

Recorded 2026-10-10 from `results/proto-inode-query-20261014-03.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/inode-query-verified-steps/analysis.md](../../../experiments/proto/archive/loops/inode-query-verified-steps/analysis.md):

> `results/proto-inode-query-20261014-03/` contains the first native/BPF KVM pair. Both `control.rc` values are zero; `compiled/verdict.csv.gz` records 720 comparisons, two admitted objects and zero errors. The native guest executes the original extracted Linux function with actual LOCK instructions. `ptrace` counts 1,870 original compare-exchanges and 180 explicit barriers and applies 1,740 planned writes at original instruction boundaries. No instructions are added to that original; assembler labels locate the two sites. Its return and all 1,024 input bytes agree with an observed clone that retains the original instructions. The independently reconstructed clone event stream supplies a separate BPF guest's oracle.

Recorded command/input/tool observations:

- `proto-inode-query-20261014-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-inode-query-20261014-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `proto-inode-query-20261014-03/ir-16.log.gz`: !37 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-inode-query-20261014-03/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-inode-query-20261014-03/compiled/control.log.gz`: libbpf: prog 'inode_query_entry': BPF program load failed: -EINVAL
- `proto-inode-query-20261014-03/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-inode-query-20261014-03/work/sources/inode-query-verified-steps/control.cpp", "/workspaces/repository/results/proto-inode-query-20261014-03/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-inode-query-20261014-03/work/control"], "rc": 0}
- `proto-inode-query-20261014-03/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-inode-query-20261014-03/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-inode-query-20261014-03/native/kernel.log.gz`: [    1.214208] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-inode-query-20261014-03/native/kernel.log.gz`: [    1.227750] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-inode-query-20261014-03/native/kernel.log.gz`: [    1.235253] busybox (70) used greatest stack depth: 13624 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 88 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-inode-query-20261014-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-inode-query-20261014-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-inode-query-20261014-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-inode-query-20261014-03.tar.gz.001.csv](proto-inode-query-20261014-03.tar.gz.001.csv).
