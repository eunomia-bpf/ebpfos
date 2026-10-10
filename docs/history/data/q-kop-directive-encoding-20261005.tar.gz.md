# q-kop-directive-encoding-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-directive-encoding-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 458,752 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Nine compiler tests pass, including the reproduced failures, symbolic values,
> positive literal bindings, intrinsic lowering and all eleven pinned data
> headers. A fresh data-pass run on the canonical matching linked module emits
> byte-identical headers and an identical 4,615-row intrinsic manifest
> (2,344 RSP reads and 2,271 RSP writes) compared with retained C++ results.
> Raw compiler inputs, before/after failures and reports are in
> `results/q-kop-directive-encoding-20261005/`.

Recorded command/input/tool observations:

- `q-kop-directive-encoding-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-kop-directive-encoding-20261005/after-0/opt.log`: 0.	Program arguments: opt -load-pass-plugin=results/q-kop-directive-encoding-20261005/p.so -passes=p-x86-koperation-data,verify -disable-output /dev/null
- `q-kop-directive-encoding-20261005/after-6/opt.log`: 0.	Program arguments: opt -load-pass-plugin=results/q-kop-directive-encoding-20261005/p.so -passes=p-x86-koperation-data,verify -disable-output /dev/null

Observed results (source statements, including failed attempts):

- `q-kop-directive-encoding-20261005/after-0/opt.log`: LLVM ERROR: unbound KOperation assembly: .zero 1
- `q-kop-directive-encoding-20261005/after-6/opt.log`: LLVM ERROR: unbound KOperation assembly: rdtsc
- `q-kop-directive-encoding-20261005/after-0/opcode-manifest.tsv`: rows=21
- `q-kop-directive-encoding-20261005/after-0/intrinsic-opcodes.tsv`: rows=0
- `q-kop-directive-encoding-20261005/after-5/opt.log`: LLVM ERROR: unbound KOperation assembly: .org 4
- `q-kop-directive-encoding-20261005/after-5/opt.log`: 0.	Program arguments: opt -load-pass-plugin=results/q-kop-directive-encoding-20261005/p.so -passes=p-x86-koperation-data,verify -disable-output /dev/null
- `q-kop-directive-encoding-20261005/after-5/opt.log`: #10 0x000070970f0144f3 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::EmitKoperationData, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) x86_ir_pass.cpp:0:0

The extract contains 16,719 observation/field/table rows from 80 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 341 regular files and read 109 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- q-kop-directive-encoding-20261005/after-0/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/after-6/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/before-6/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/before-6/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-directive-encoding-20261005/before-6/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/after-3/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/before-7/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/before-7/candidate-opcodes.tsv: 2 rows disagree with the table header

34 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [q-kop-directive-encoding-20261005.tar.gz.001.csv](q-kop-directive-encoding-20261005.tar.gz.001.csv), [q-kop-directive-encoding-20261005.tar.gz.002.csv](q-kop-directive-encoding-20261005.tar.gz.002.csv), [q-kop-directive-encoding-20261005.tar.gz.003.csv](q-kop-directive-encoding-20261005.tar.gz.003.csv).
