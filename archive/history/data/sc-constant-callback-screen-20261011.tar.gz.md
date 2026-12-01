# sc-constant-callback-screen-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-constant-callback-screen-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CONSTANT-CALLBACK-SCREEN-20261011.md](../../archive/experiments/sc-static-calls/CONSTANT-CALLBACK-SCREEN-20261011.md):

> Key CSV. Raw
> `results/sc-constant-callback-screen-20261011/`, compressed after publication
> as `results/sc-constant-callback-screen-20261011.tar.gz`, retains frozen sources,
> withheld patch, query outputs, paired compiler commands/logs, saved WK rows,
> controls and initial failures. LLVM 18.1.3, libbpf v1.3; the recipe references
> WK's `9aa2fda47` guest BTF in place. Canonical IR/BTF/images remain referenced
> in place; only four selected bodies are extracted.

Recorded command/input/tool observations:

- `sc-constant-callback-screen-20261011/identity.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-constant-callback-screen-20261011/static-tests/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-fixed-callback-20261011/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/.build/sc-fixed-callback-20261011/static-tests/lowered.bc -disable-output
- `sc-constant-callback-screen-20261011/static-tests/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-fixed-callback-20261011/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/.build/sc-fixed-callback-20261011/static-tests/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-constant-callback-screen-20261011/baseline-compile/assembly-requirements.log`: error: unlowered x86 assembly: segmented opcode=INC32m; typed CPU/context storage binding required in find_lowest_rq
- `sc-constant-callback-screen-20261011/baseline-current-compile/assembly-requirements.log`: error: unlowered x86 assembly: segmented opcode=INC32m; typed CPU/context storage binding required in find_lowest_rq
- `sc-constant-callback-screen-20261011/baseline-compile/commands.json`: [0].status=0
- `sc-constant-callback-screen-20261011/baseline-compile/commands.json`: [1].status=0
- `sc-constant-callback-screen-20261011/static-tests.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-constant-callback-screen-20261011/static-tests.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-constant-callback-screen-20261011/static-tests.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,556 regular files and read 233 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-constant-callback-screen-20261011.tar.gz.001.csv](sc-constant-callback-screen-20261011.tar.gz.001.csv), [sc-constant-callback-screen-20261011.tar.gz.002.csv](sc-constant-callback-screen-20261011.tar.gz.002.csv), [sc-constant-callback-screen-20261011.tar.gz.003.csv](sc-constant-callback-screen-20261011.tar.gz.003.csv), [sc-constant-callback-screen-20261011.tar.gz.004.csv](sc-constant-callback-screen-20261011.tar.gz.004.csv), [sc-constant-callback-screen-20261011.tar.gz.005.csv](sc-constant-callback-screen-20261011.tar.gz.005.csv), [sc-constant-callback-screen-20261011.tar.gz.006.csv](sc-constant-callback-screen-20261011.tar.gz.006.csv), [sc-constant-callback-screen-20261011.tar.gz.007.csv](sc-constant-callback-screen-20261011.tar.gz.007.csv), [sc-constant-callback-screen-20261011.tar.gz.008.csv](sc-constant-callback-screen-20261011.tar.gz.008.csv), [sc-constant-callback-screen-20261011.tar.gz.009.csv](sc-constant-callback-screen-20261011.tar.gz.009.csv), [sc-constant-callback-screen-20261011.tar.gz.010.csv](sc-constant-callback-screen-20261011.tar.gz.010.csv), [sc-constant-callback-screen-20261011.tar.gz.011.csv](sc-constant-callback-screen-20261011.tar.gz.011.csv).
