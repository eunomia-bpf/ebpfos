# proto-printk-sequence-verified-steps-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-printk-sequence-verified-steps-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto printk sequence verified steps 20261011 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-printk-sequence-verified-steps-20261011-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-printk-sequence-verified-steps-20261011-02/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-printk-sequence-verified-steps-20261011-02/source-ir.log.gz`: !3 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-printk-sequence-verified-steps-20261011-02/source-ir.log.gz`: !317 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !318}
- `proto-printk-sequence-verified-steps-20261011-02/source-ir.log.gz`: !1117 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1118}
- `proto-printk-sequence-verified-steps-20261011-02/source-extraction.log.gz`: {"argv": ["llvm-extract-18", "--recursive", "--func=prb_next_reserve_seq", "/workspaces/repository/.build/wk-whole-kernel/20261011T210138Z/prepared/linked.bc", "-o", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-02/work/source.bc"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-02/source-ir.log.gz`: {"argv": ["llvm-dis-18", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-02/work/source.bc", "-o", "-"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-02/failure.log.gz`: /workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-02/work/sources/printk-sequence-verified-steps/shape.cpp:149:73: error: member access into incomplete type 'llvm::InlineAsm'
- `proto-printk-sequence-verified-steps-20261011-02/failure.log.gz`: /workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-02/work/sources/printk-sequence-verified-steps/shape.cpp:150:27: error: incomplete type 'llvm::InlineAsm' named in nested name specifier
- `proto-printk-sequence-verified-steps-20261011-02/failure.log.gz`: /workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-02/work/sources/printk-sequence-verified-steps/shape.cpp:150:50: error: member access into incomplete type 'llvm::InlineAsm'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-printk-sequence-verified-steps-20261011-02.tar.gz.001.csv](proto-printk-sequence-verified-steps-20261011-02.tar.gz.001.csv).
