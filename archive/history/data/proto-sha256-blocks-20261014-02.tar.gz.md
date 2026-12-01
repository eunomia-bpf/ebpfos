# proto-sha256-blocks-20261014-02.tar.gz

Recorded 2026-10-10 from `results/proto-sha256-blocks-20261014-02.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/sha256-blocks-verified-steps/analysis.md](../../../experiments/proto/archive/loops/sha256-blocks-verified-steps/analysis.md):

> `results/proto-sha256-blocks-20261014-02/` contains the complete separate native/BPF KVM pair. Both `control.rc` values are zero. `compiled/verdict.csv.gz` records 80 comparisons, two admitted objects, zero errors. Forty originals cover 240 blocks, including twenty unaligned-input and ten input/state-alias cases. Original native code has its actual local schedule; the observed clone's private schedule is exposed for comparison. All external final bytes agree. Both compiled forms exactly match every native read/write/edge event and every pending/final input-byte prefix, including persistent scratch and untouched input. Done/invalid re-entry and the pending sentinel pass too.

Recorded command/input/tool observations:

- `proto-sha256-blocks-20261014-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-sha256-blocks-20261014-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-sha256-blocks-20261014-02/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-sha256-blocks-20261014-02/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-sha256-blocks-20261014-02/compiled/control.log.gz`: libbpf: prog 'sha256_blocks_entry': BPF program load failed: -E2BIG
- `proto-sha256-blocks-20261014-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-sha256-blocks-20261014-02/work/sources/sha256-blocks-verified-steps/control.cpp", "/workspaces/repository/results/proto-sha256-blocks-20261014-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-sha256-blocks-20261014-02/work/control"], "rc": 0}
- `proto-sha256-blocks-20261014-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-sha256-blocks-20261014-02/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-sha256-blocks-20261014-02/native/kernel.log.gz`: [    1.520275] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-sha256-blocks-20261014-02/native/kernel.log.gz`: [    1.536349] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-sha256-blocks-20261014-02/native/kernel.log.gz`: [    1.541089] busybox (70) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 81 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-sha256-blocks-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sha256-blocks-20261014-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sha256-blocks-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-sha256-blocks-20261014-02.tar.gz.001.csv](proto-sha256-blocks-20261014-02.tar.gz.001.csv).
