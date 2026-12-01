# proto-hash-contains-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-hash-contains-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/hash-contains-verified-steps/README.md](../../../experiments/proto/archive/loops/hash-contains-verified-steps/README.md):

> **What it teaches.** Returning at both source backedges retains the combined
> predicate: a filter miss skips the exclusion walk; an empty filter permits it;
> an exclusion match rejects the address. A phase identifies which walk resumes.
> No chain cap or count-derived limit is introduced. Source reads remain
> diagnostic nofault reads; typed memory, RCU lifetime and compiled re-entry
> remain open. No timing or whole-image admission gain is claimed.
>
> Analysis, measurements, comparisons,
> native observations, attempt.
> Compressed raw: `results/proto-hash-contains-verified-steps-20261012-01/`.
>
> ```sh
> python3 experiments/proto/archive/loops/hash-contains-verified-steps/run.py --out results/<fresh-run>
> python3 experiments/proto/archive/loops/hash-contains-verified-steps/extract.py --raw results/<fresh-run>
> ```

Recorded command/input/tool observations:

- `proto-hash-contains-verified-steps-20261012-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-hash-contains-verified-steps-20261012-01/ir-16.log.gz`: !44 = distinct !DICompileUnit(language: DW_LANG_C11, file: !45, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-hash-contains-verified-steps-20261012-01/ir-16.log.gz`: !51 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-hash-contains-verified-steps-20261012-01/ir-16.log.gz`: !373 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !374}
- `proto-hash-contains-verified-steps-20261012-01/ir-16.log.gz`: !1174 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1175}
- `proto-hash-contains-verified-steps-20261012-01/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/1.bc", "-o", "/workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/1.o"], "rc": 0}
- `proto-hash-contains-verified-steps-20261012-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/shape", "/workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/0.bc"], "rc": 0}
- `proto-hash-contains-verified-steps-20261012-01/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/0.o"], "rc": 0}
- `proto-hash-contains-verified-steps-20261012-01/native/kernel.log.gz`: [    1.780355] control (73) used greatest stack depth: 13680 bytes left
- `proto-hash-contains-verified-steps-20261012-01/stack-1.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/1.o"], "rc": 0}
- `proto-hash-contains-verified-steps-20261012-01/stack-1.log.gz`: File: /workspaces/repository/results/proto-hash-contains-verified-steps-20261012-01/work/1.o

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 83 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-hash-contains-verified-steps-20261012-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hash-contains-verified-steps-20261012-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hash-contains-verified-steps-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-hash-contains-verified-steps-20261012-01.tar.gz.001.csv](proto-hash-contains-verified-steps-20261012-01.tar.gz.001.csv).
