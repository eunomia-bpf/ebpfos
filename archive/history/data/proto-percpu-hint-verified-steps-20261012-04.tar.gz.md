# proto-percpu-hint-verified-steps-20261012-04.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-hint-verified-steps-20261012-04.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/percpu-hint-verified-steps/README.md](../../../experiments/proto/archive/loops/percpu-hint-verified-steps/README.md):

> ```sh
> python3 experiments/proto/archive/loops/percpu-hint-verified-steps/run.py --out results/<fresh-run>
> python3 experiments/proto/archive/loops/percpu-hint-verified-steps/extract.py \
>   --raw results/proto-percpu-hint-verified-steps-20261012-04 \
>   --failed-build results/proto-percpu-hint-verified-steps-20261012-01 \
>   --failed-load results/proto-percpu-hint-verified-steps-20261012-02 \
>   --failed-writer results/proto-percpu-hint-verified-steps-20261012-03
> ```

Recorded command/input/tool observations:

- `proto-percpu-hint-verified-steps-20261012-04/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-hint-verified-steps-20261012-04/ir-16.log.gz`: !35 = distinct !DICompileUnit(language: DW_LANG_C11, file: !36, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-hint-verified-steps-20261012-04/ir-16.log.gz`: !42 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-percpu-hint-verified-steps-20261012-04/final-check.json.gz`: csv_bytes.failed-admission.csv=646
- `proto-percpu-hint-verified-steps-20261012-04/ir-16.log.gz`: !364 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !365}
- `proto-percpu-hint-verified-steps-20261012-04/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/1.bc", "-o", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/1.o"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-04/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/shape", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/0.bc"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-04/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/0.o"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-04/native-shape.log.gz`: {"argv": ["/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/shape", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/source.bc", "native", "0", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/native.bc"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-04/stack-1.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/1.o"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-04/stack-1.log.gz`: File: /workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-04/work/1.o

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 86 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-percpu-hint-verified-steps-20261012-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-hint-verified-steps-20261012-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-hint-verified-steps-20261012-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-percpu-hint-verified-steps-20261012-04.tar.gz.001.csv](proto-percpu-hint-verified-steps-20261012-04.tar.gz.001.csv).
