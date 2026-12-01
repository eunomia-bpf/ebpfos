# proto-ring-buffer-validate-20261013-01.tar.gz

Recorded 2026-10-10 from `results/proto-ring-buffer-validate-20261013-01.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/ring-buffer-validate-verified-steps/analysis.md](../../../experiments/proto/archive/loops/ring-buffer-validate-verified-steps/analysis.md):

> Raw **`results/proto-ring-buffer-validate-20261013-preflight/`** records the
> initial extraction refusal for an already-inlined `rb_read_data_buffer`,
> root-only inspection, corrected real callee selection and layout queries.
> These host setup attempts supply no verifier or execution verdict.
> **`results/proto-ring-buffer-validate-20261013-01/`** retains the complete
> frozen compiler/controller sources, LLVM IR, objects, separate native and
> compiled KVM output, libbpf/verifier logs and guest identities. This first
> complete pair passes; no guest failure is hidden. Attempts.

Recorded command/input/tool observations:

- `proto-ring-buffer-validate-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-ring-buffer-validate-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-ring-buffer-validate-20261013-01/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-ring-buffer-validate-20261013-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-ring-buffer-validate-20261013-01/compiled/control.log.gz`: libbpf: prog 'rb_validate_entry': BPF program load failed: -E2BIG
- `proto-ring-buffer-validate-20261013-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-ring-buffer-validate-20261013-01/work/sources/ring-buffer-validate-verified-steps/control.cpp", "/workspaces/repository/results/proto-ring-buffer-validate-20261013-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-ring-buffer-validate-20261013-01/work/control"], "rc": 0}
- `proto-ring-buffer-validate-20261013-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-ring-buffer-validate-20261013-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-ring-buffer-validate-20261013-01/native/kernel.log.gz`: [    1.722765] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-ring-buffer-validate-20261013-01/native/kernel.log.gz`: [    1.737760] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-ring-buffer-validate-20261013-01/native/kernel.log.gz`: [    1.760842] busybox (73) used greatest stack depth: 13808 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-ring-buffer-validate-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ring-buffer-validate-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ring-buffer-validate-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-ring-buffer-validate-20261013-01.tar.gz.001.csv](proto-ring-buffer-validate-20261013-01.tar.gz.001.csv).
