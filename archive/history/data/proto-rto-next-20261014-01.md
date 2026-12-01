# proto-rto-next-20261014-01

Recorded 2026-10-10 from `results/proto-rto-next-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/rto-next-verified-steps/README.md](../../../experiments/proto/archive/loops/rto-next-verified-steps/README.md):

> Compressed raw: `results/proto-rto-next-20261014-preflight/`, `results/proto-rto-next-20261014-01/` and `results/proto-rto-next-20261014-02/`, described in analysis and attempts.csv. LLVM 18.1.3 and the existing diagnostic Linux 7.1.8 image are recorded separately from WK's compiler/image. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

Recorded command/input/tool observations:

- `proto-rto-next-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-rto-next-20261014-01/source-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-rto-next-20261014-01/fixture-gs-binding.log.gz`: LLVM ERROR: Expected existing current CPU pointer selection
- `proto-rto-next-20261014-01/selection.json.gz`: per_function.failure_cause=loop_bound: infinite loop detected at insn #
- `proto-rto-next-20261014-01/existing-count-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/results/proto-rto-next-20261014-01/work/cttz.so", "-passes=ebpfos-lower-cttz", "/workspaces/repository/results/proto-rto-next-20261014-01/work/machine.bc", "-o", "/workspaces/repository/results/proto-rto-next-20261014-01/work/integer.bc"], "rc": 0}
- `proto-rto-next-20261014-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-rto-next-20261014-01/work/sources/rto-next-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-rto-next-20261014-01/work/reader.bc"], "rc": 0}
- `proto-rto-next-20261014-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/rto-next-verified-steps/run.py", line 52, in main
- `proto-rto-next-20261014-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/rto-next-verified-steps/run.py", line 10, in command
- `proto-rto-next-20261014-01/failure.log.gz`: RuntimeError: fixture-gs-binding: LLVM ERROR: Expected existing current CPU pointer selection

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-rto-next-20261014-01.001.csv](proto-rto-next-20261014-01.001.csv).
