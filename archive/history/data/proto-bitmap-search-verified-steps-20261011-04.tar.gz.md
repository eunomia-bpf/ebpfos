# proto-bitmap-search-verified-steps-20261011-04.tar.gz

Recorded 2026-10-10 from `results/proto-bitmap-search-verified-steps-20261011-04.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bitmap-search-verified-steps/analysis.md](../../../experiments/proto/archive/loops/bitmap-search-verified-steps/analysis.md):

> - `results/proto-bitmap-search-verified-steps-20261011-01/` stops during host
>   construction (-6): the old source still references its reader after the
>   adapter is cloned. Removing that dead original before adapting the reader
>   repairs construction. A duplicate module insertion after `CloneFunction`
>   is also removed before native construction; it never executes.
> - `results/proto-bitmap-search-verified-steps-20261011-02/` completes native
>   tests but rejects both offered objects. Trace arithmetic subtracts a typed
>   map pointer from an encoded address; the primitive also loses the type of
>   its spilled interior record pointer. No BPF entry executes.
> - `results/proto-bitmap-search-verified-steps-20261011-03/` uses two scalar
>   addresses for the diagnostic trace; unsplit now reaches its real loop
>   refusal. The primitive still rejects its scalar reload after 21 processed
>   instructions; no BPF entry executes.
> - `results/proto-bitmap-search-verified-steps-20261011-04/` uses the record
>   argument directly for the encoded-address tail, preserving its type and
>   reducing the record from 176 to 168 bytes. All loads/comparisons complete,
>   but review finds `nofree` inherited on the effectful native observation
>   clone. The final attempt drops the clone's old attributes. Uninstrumented
>   native source facts remain. All three BPF objects and every native output
>   are byte-identical between attempts four and five; only five is reported.

Recorded command/input/tool observations:

- `proto-bitmap-search-verified-steps-20261011-04/ir-16.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-search-verified-steps-20261011-04/ir-1.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-search-verified-steps-20261011-04/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-bitmap-search-verified-steps-20261011-04/ir-16.log.gz`: read.error:                                       ; preds = %load
- `proto-bitmap-search-verified-steps-20261011-04/ir-1.log.gz`: read.error:                                       ; preds = %load
- `proto-bitmap-search-verified-steps-20261011-04/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/1.bc", "-o", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/1.o"], "rc": 0}
- `proto-bitmap-search-verified-steps-20261011-04/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/shape", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/lowered.bc", "bpf", "0", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/0.bc"], "rc": 0}
- `proto-bitmap-search-verified-steps-20261011-04/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/0.o"], "rc": 0}
- `proto-bitmap-search-verified-steps-20261011-04/native/kernel.log.gz`: [    1.289913] busybox (70) used greatest stack depth: 13840 bytes left
- `proto-bitmap-search-verified-steps-20261011-04/stack-1.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/1.o"], "rc": 0}
- `proto-bitmap-search-verified-steps-20261011-04/stack-1.log.gz`: File: /workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-04/work/1.o

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 72 regular files and read 43 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-bitmap-search-verified-steps-20261011-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-search-verified-steps-20261011-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-search-verified-steps-20261011-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-bitmap-search-verified-steps-20261011-04.tar.gz.001.csv](proto-bitmap-search-verified-steps-20261011-04.tar.gz.001.csv).
