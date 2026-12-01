# proto-rb-erase-cached-20261013-01

Recorded 2026-10-10 from `results/proto-rb-erase-cached-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/rb-erase-cached-verified-steps/analysis.md](../../../experiments/proto/archive/loops/rb-erase-cached-verified-steps/analysis.md):

> - `results/proto-rb-erase-cached-20261013-preflight/`: failed old-linker lookup,
>   current-linker extraction, canonical physical `void` definition and corrected
>   source preparation. The first pointer-result expectation refuses before
>   creating a leaf. Current header spelling cannot override the actual ABI.
> - `results/proto-rb-erase-cached-20261013-01/`: frozen initial sources and
>   missing-leaf setup failure; no KVM or verifier verdict.
> - `results/proto-rb-erase-cached-20261013-02/`: corrected void-native ABI,
>   frozen compiler/reader/controller, emitted IR/objects, image/compiler
>   identities, owned KVM commands, both serial outputs, three verifier logs,
>   full original/observed final inputs and every comparison. The original stays
>   void; the returning-step wrapper's zero completion cell is diagnostic only.

Recorded command/input/tool observations:

- `proto-rb-erase-cached-20261013-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-rb-erase-cached-20261013-01/selection.json.gz`: per_function.failure_cause=loop_bound: infinite loop detected at insn #
- `proto-rb-erase-cached-20261013-01/selection.json.gz`: per_function.failure_owner=U
- `proto-rb-erase-cached-20261013-01/shape-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "/workspaces/repository/results/proto-rb-erase-cached-20261013-01/work/sources/rb-erase-cached-verified-steps/shape.cpp", "-o", "/workspaces/repository/results/proto-rb-erase-cached-20261013-01/work/shape"], "rc": 0}
- `proto-rb-erase-cached-20261013-01/shape-build.log.gz`: In file included from /workspaces/repository/results/proto-rb-erase-cached-20261013-01/work/sources/rb-erase-cached-verified-steps/shape.cpp:3:
- `proto-rb-erase-cached-20261013-01/shape-build.log.gz`: /workspaces/repository/results/proto-rb-erase-cached-20261013-01/work/sources/rb-erase-cached-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-rb-erase-cached-20261013-01/selection.json.gz`: per_function.own_body_verdict=rejected
- `proto-rb-erase-cached-20261013-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/rb-erase-cached-verified-steps/run.py", line 32, in main
- `proto-rb-erase-cached-20261013-01/failure.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: 'results/proto-rb-erase-cached-20261013-preflight/leaf.bc.gz'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-rb-erase-cached-20261013-01.001.csv](proto-rb-erase-cached-20261013-01.001.csv).
