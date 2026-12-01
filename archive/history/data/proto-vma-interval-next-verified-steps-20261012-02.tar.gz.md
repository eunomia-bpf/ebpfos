# proto-vma-interval-next-verified-steps-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-vma-interval-next-verified-steps-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/vma-interval-next-verified-steps/analysis.md](../../../experiments/proto/archive/loops/vma-interval-next-verified-steps/analysis.md):

> The final completed native and eBPF KVM runs are under
> `results/proto-vma-interval-next-verified-steps-20261012-02/`. The expected
> unsplit refusal is `The sequence of 8193 jumps is too complex.`, at 98,310
> processed instructions and 1,040 states. The same existing compiler cut
> admits the primitive at 362 instructions/27 states and the sixteen-call group
> at 419/34. Both primitive and group retain named independent global successes.
> The limit is still 1,000,000. There are three cut backedges, 29 conservative
> spill cells and a 280-byte record. No live-value encoding, verifier rule or
> budget changes for this experiment.

Recorded command/input/tool observations:

- `proto-vma-interval-next-verified-steps-20261012-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-vma-interval-next-verified-steps-20261012-02/ir-16.log.gz`: !45 = distinct !DICompileUnit(language: DW_LANG_C11, file: !46, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-vma-interval-next-verified-steps-20261012-02/ir-16.log.gz`: !52 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-vma-interval-next-verified-steps-20261012-02/ir-16.log.gz`: !402 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !403}
- `proto-vma-interval-next-verified-steps-20261012-02/ir-16.log.gz`: !1203 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1204}
- `proto-vma-interval-next-verified-steps-20261012-02/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-vma-interval-next-verified-steps-20261012-02/work/1.bc", "-o", "/workspaces/repository/results/proto-vma-interval-next-verified-steps-20261012-02/work/1.o"], "rc": 0}
- `proto-vma-interval-next-verified-steps-20261012-02/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-vma-interval-next-verified-steps-20261012-02/work/shape", "/workspaces/repository/results/proto-vma-interval-next-verified-steps-20261012-02/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-vma-interval-next-verified-steps-20261012-02/work/0.bc"], "rc": 0}
- `proto-vma-interval-next-verified-steps-20261012-02/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-vma-interval-next-verified-steps-20261012-02/work/0.o"], "rc": 0}
- `proto-vma-interval-next-verified-steps-20261012-02/analysis.md.gz`: invalid control positions refuse without modifying the record or inputs.
- `proto-vma-interval-next-verified-steps-20261012-02/analysis.md.gz`: new carried-state representation or a replacement for the first result.
- `proto-vma-interval-next-verified-steps-20261012-02/analysis.md.gz`: [first-search prototype](../vma-interval-search-verified-steps/README.md) lists

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 74 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-vma-interval-next-verified-steps-20261012-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-vma-interval-next-verified-steps-20261012-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-vma-interval-next-verified-steps-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-vma-interval-next-verified-steps-20261012-02.tar.gz.001.csv](proto-vma-interval-next-verified-steps-20261012-02.tar.gz.001.csv).
