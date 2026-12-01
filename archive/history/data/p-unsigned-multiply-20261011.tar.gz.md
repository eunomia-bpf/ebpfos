# p-unsigned-multiply-20261011.tar.gz

Recorded 2026-10-10 from `results/p-unsigned-multiply-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/unsigned-multiply-20261011.md](../../../experiments/p-asm-files/unsigned-multiply-20261011.md):

> Key CSV cites
> `results/p-unsigned-multiply-20261011/`, compressed as its adjacent `.tar.gz`.
> LLVM 18.1.3; native oracle and admission use canonical Linux 7.1.8, eBPF
> execution uses WK's existing L1 `3fde97bea` image. No verifier change or
> budget change. The original body is loaded, never executed.

Recorded command/input/tool observations:

- `p-unsigned-multiply-20261011/all-assembly/commands.txt`: clang++-18 -O2 /workspaces/repository/tools/componentizer/plan/asm_file_batch.cpp -I/usr/lib/llvm-18/include -std=c++17 -fno-exceptions -funwind-tables -D_GNU_SOURCE -D__STDC_CONSTANT_MACROS -D__STDC_FORMAT_MACROS -D__STDC_LIMIT_MACROS -L/usr/lib/llvm-18/lib -lLLVM-18 -o /workspaces/repository/.build/p-unsigned-multiply-20261011/batch/batch
- `p-unsigned-multiply-20261011/all-assembly/commands.txt`: clang++-18 -O2 -shared -fPIC -DEBPFOS_ASM_BATCH_PLUGIN /workspaces/repository/tools/componentizer/plan/asm_file_batch.cpp -I/usr/lib/llvm-18/include -std=c++17 -fno-exceptions -funwind-tables -D_GNU_SOURCE -D__STDC_CONSTANT_MACROS -D__STDC_FORMAT_MACROS -D__STDC_LIMIT_MACROS -L/usr/lib/llvm-18/lib -lLLVM-18 -o /workspaces/repository/.build/p-unsigned-multiply-20261011/batch/batch.so
- `p-unsigned-multiply-20261011/all-assembly/commands.txt`: python3 /workspaces/repository/experiments/p-asm-files/prepare-batch.py --out /workspaces/repository/results/p-unsigned-multiply-20261011/all-assembly/catalog.json

Observed results (source statements, including failed attempts):

- `p-unsigned-multiply-20261011/all-assembly/report-current.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-unsigned-multiply-20261011/all-assembly/report-current.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-unsigned-multiply-20261011/all-assembly/report-current.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-unsigned-multiply-20261011/verification.json`: assembly_counts.unavailable=38
- `p-unsigned-multiply-20261011/verification.json`: assembly_counts.caller_variants=5
- `p-unsigned-multiply-20261011/verification.json`: assembly_statuses_equal=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 138 regular files and read 96 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-unsigned-multiply-20261011.tar.gz.001.csv](p-unsigned-multiply-20261011.tar.gz.001.csv).
