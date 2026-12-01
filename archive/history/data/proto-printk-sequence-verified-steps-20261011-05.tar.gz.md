# proto-printk-sequence-verified-steps-20261011-05.tar.gz

Recorded 2026-10-10 from `results/proto-printk-sequence-verified-steps-20261011-05.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/printk-sequence-verified-steps/analysis.md](../../../experiments/proto/archive/loops/printk-sequence-verified-steps/analysis.md):

> - `results/proto-printk-sequence-verified-steps-20261011-01/` and `-02/`
>   stop at host compilation because `InlineAsm` was incomplete without its
>   header. Attempt two includes selective-loop preparation but emits no object.
> - `results/proto-printk-sequence-verified-steps-20261011-03/` stops while
>   linking the reader: `wchar_size` differs between ordinary C and kernel IR.
>   Compiling the fixture with `-fshort-wchar` repairs that module flag mismatch.
> - `results/proto-printk-sequence-verified-steps-20261011-04/` completes
>   148 native cases, then rejects the unsplit and single-step loads: the
>   observer incorrectly treated the adapter's record input-address slot as a
>   source load and passed a typed record pointer to a scalar helper argument.
>   No BPF entry executes. The observer now excludes record-relative loads.
> - `results/proto-printk-sequence-verified-steps-20261011-05/` completes
>   all 160 native and 320 JIT comparisons after adding advancing retries and
>   UINT64_MAX. The step still inherits the source's hidden visibility and
>   receives caller-context verification; the group verifies independently.
>   It uses 693/6,460 processed instructions for one/sixteen-call entries.
> - `results/proto-printk-sequence-verified-steps-20261011-06/` publishes
>   the existing step record interface with default visibility after cloning.
>   Both primitive and group now verify independently. One-call work remains
>   693 processed instructions; sixteen-call work falls from 6,460 to 756.
>   The complete comparison counts, native outputs and loaded program/JIT sizes
>   match attempt five. Host com [context excerpt ends]

Recorded command/input/tool observations:

- `proto-printk-sequence-verified-steps-20261011-05/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-printk-sequence-verified-steps-20261011-05/ir-16.log.gz`: !45 = distinct !DICompileUnit(language: DW_LANG_C11, file: !46, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-printk-sequence-verified-steps-20261011-05/ir-16.log.gz`: !52 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-printk-sequence-verified-steps-20261011-05/ir-16.log.gz`: !356 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !357}
- `proto-printk-sequence-verified-steps-20261011-05/ir-16.log.gz`: !1156 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1157}
- `proto-printk-sequence-verified-steps-20261011-05/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/1.bc", "-o", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/1.o"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-05/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/shape", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/0.bc"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-05/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/0.o"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-05/native/kernel.log.gz`: [   15.437632] busybox (71) used greatest stack depth: 13800 bytes left
- `proto-printk-sequence-verified-steps-20261011-05/stack-1.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/1.o"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-05/stack-1.log.gz`: File: /workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-05/work/1.o

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 70 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-printk-sequence-verified-steps-20261011-05/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-printk-sequence-verified-steps-20261011-05/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-printk-sequence-verified-steps-20261011-05/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-printk-sequence-verified-steps-20261011-05.tar.gz.001.csv](proto-printk-sequence-verified-steps-20261011-05.tar.gz.001.csv).
