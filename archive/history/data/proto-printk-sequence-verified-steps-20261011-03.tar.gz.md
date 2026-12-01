# proto-printk-sequence-verified-steps-20261011-03.tar.gz

Recorded 2026-10-10 from `results/proto-printk-sequence-verified-steps-20261011-03.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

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

- `proto-printk-sequence-verified-steps-20261011-03/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-printk-sequence-verified-steps-20261011-03/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-printk-sequence-verified-steps-20261011-03/source-ir.log.gz`: !3 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-printk-sequence-verified-steps-20261011-03/reader-link.log.gz`: error: linking module flags 'wchar_size': IDs have conflicting values in '/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/reader.bc' and 'llvm-link'
- `proto-printk-sequence-verified-steps-20261011-03/source-ir.log.gz`: !317 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !318}
- `proto-printk-sequence-verified-steps-20261011-03/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/sources/printk-sequence-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/reader.bc"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-03/source-extraction.log.gz`: {"argv": ["llvm-extract-18", "--recursive", "--func=prb_next_reserve_seq", "/workspaces/repository/.build/wk-whole-kernel/20261011T210138Z/prepared/linked.bc", "-o", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/source.bc"], "rc": 0}
- `proto-printk-sequence-verified-steps-20261011-03/reader-link.log.gz`: {"argv": ["llvm-link-18", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/source.bc", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/reader.bc", "-o", "/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/combined.bc"], "rc": 1}
- `proto-printk-sequence-verified-steps-20261011-03/failure.log.gz`: RuntimeError: reader-link: warning: Linking two modules of different data layouts: '/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/reader.bc' is 'e-m:e-p:64:64-i64:64-i128:128-n32:64-S128' whereas 'llvm-link' is 'e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128'
- `proto-printk-sequence-verified-steps-20261011-03/failure.log.gz`: warning: Linking two modules of different target triples: '/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/reader.bc' is 'bpf' whereas 'llvm-link' is 'x86_64-unknown-linux-gnu'
- `proto-printk-sequence-verified-steps-20261011-03/failure.log.gz`: error: linking module flags 'wchar_size': IDs have conflicting values in '/workspaces/repository/results/proto-printk-sequence-verified-steps-20261011-03/work/reader.bc' and 'llvm-link'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-printk-sequence-verified-steps-20261011-03.tar.gz.001.csv](proto-printk-sequence-verified-steps-20261011-03.tar.gz.001.csv).
