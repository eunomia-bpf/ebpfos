# proto-deadline-next-20261013-01

Recorded 2026-10-10 from `results/proto-deadline-next-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/deadline-next-verified-steps/analysis.md](../../../experiments/proto/archive/loops/deadline-next-verified-steps/analysis.md):

> The first object build, `results/proto-deadline-next-20261013-01/`, fails before
> any guest: the selected module retains unrelated translation-unit assembly,
> including native return thunks. LLVM BPF reports `invalid register/token name`
> and cannot write a native NOP sequence. The selected function itself has no
> assembly or external callee. Clearing only that unused module assembly repairs
> preparation; the source function's instructions and reads are unchanged. This
> is extraction repair, not an assembly lowering. The preflight checks complete
> source layouts before reducing metadata; an initial `strip-debug` pass spelling
> was corrected to LLVM 18's `--strip-debug` option. Attempts.

Recorded command/input/tool observations:

- `proto-deadline-next-20261013-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-deadline-next-20261013-01/codegen-0.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -stack-size-section -filetype=obj /workspaces/repository/results/proto-deadline-next-20261013-01/work/0.bc -o /workspaces/repository/results/proto-deadline-next-20261013-01/work/0.o
- `proto-deadline-next-20261013-01/source-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-deadline-next-20261013-01/codegen-0.log.gz`: <inline asm>:100:1: error: invalid register/token name
- `proto-deadline-next-20261013-01/codegen-0.log.gz`: <inline asm>:100:6: error: invalid register/token name
- `proto-deadline-next-20261013-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-deadline-next-20261013-01/work/sources/deadline-next-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-deadline-next-20261013-01/work/reader.bc"], "rc": 0}
- `proto-deadline-next-20261013-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/deadline-next-verified-steps/run.py", line 10, in command
- `proto-deadline-next-20261013-01/failure.log.gz`: RuntimeError: codegen-0: 22: error: invalid register/token name
- `proto-deadline-next-20261013-01/failure.log.gz`: LLVM ERROR: unable to write nop sequence of 1 bytes

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 19 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-deadline-next-20261013-01.001.csv](proto-deadline-next-20261013-01.001.csv).
