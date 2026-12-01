# proto-bitmap-search-verified-steps-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-bitmap-search-verified-steps-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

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

- `proto-bitmap-search-verified-steps-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-bitmap-search-verified-steps-20261011-01/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-search-verified-steps-20261011-01/source-ir.log.gz`: !3 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-bitmap-search-verified-steps-20261011-01/shape-0.log.gz`: LLVM ERROR: Unexpected remaining word reader use
- `proto-bitmap-search-verified-steps-20261011-01/source-ir.log.gz`: !317 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !318}
- `proto-bitmap-search-verified-steps-20261011-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-01/work/shape", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-01/work/lowered.bc", "bpf", "0", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-01/work/0.bc"], "rc": -6}
- `proto-bitmap-search-verified-steps-20261011-01/source-extraction.log.gz`: {"argv": ["llvm-extract-18", "--func=_find_next_bit", "/workspaces/repository/.build/wk-whole-kernel/20261011T210138Z/prepared/linked.bc", "-o", "/workspaces/repository/results/proto-bitmap-search-verified-steps-20261011-01/work/source.bc"], "rc": 0}
- `proto-bitmap-search-verified-steps-20261011-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/bitmap-search-verified-steps/run.py", line 27, in main
- `proto-bitmap-search-verified-steps-20261011-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/bitmap-search-verified-steps/run.py", line 11, in command
- `proto-bitmap-search-verified-steps-20261011-01/failure.log.gz`: RuntimeError: shape-0: LLVM ERROR: Unexpected remaining word reader use

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-bitmap-search-verified-steps-20261011-01.tar.gz.001.csv](proto-bitmap-search-verified-steps-20261011-01.tar.gz.001.csv).
