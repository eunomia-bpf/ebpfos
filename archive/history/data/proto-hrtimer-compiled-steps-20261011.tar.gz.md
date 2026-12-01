# proto-hrtimer-compiled-steps-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-hrtimer-compiled-steps-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/hrtimer-compiled-steps/README.md](../../../experiments/proto/archive/loops/hrtimer-compiled-steps/README.md):

> **Analysis, data and raw:** analysis.md cites
> `results/proto-hrtimer-compiled-steps-20261011/`, including the failed host
> build and both native runs. Adjacent CSVs retain the key data; raw is
> compressed and retained. No product edit, canonical image/IR/BTF copy,
> timing-methodology study or whole-image batch.

Recorded command/input/tool observations:

- `proto-hrtimer-compiled-steps-20261011/attempt-3/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-hrtimer-compiled-steps-20261011/attempt-3/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-hrtimer-compiled-steps-20261011/attempt-3/input-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-hrtimer-compiled-steps-20261011/attempt-1/shape-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/hrtimer-compiled-steps/shape.cpp:138:62: error: no member named 'NoModuleLevelChanges' in 'llvm::CloneFunctionChangeType'
- `proto-hrtimer-compiled-steps-20261011/attempt-1/run.log.gz`: RuntimeError: shape-build: /workspaces/repository/experiments/proto/archive/loops/hrtimer-compiled-steps/shape.cpp:138:62: error: no member named 'NoModuleLevelChanges' in 'llvm::CloneFunctionChangeType'
- `proto-hrtimer-compiled-steps-20261011/commit.log.gz`: [main 340502e6c] proto: cut actual hrtimer retry loops into verified steps
- `proto-hrtimer-compiled-steps-20261011/commit.log.gz`: create mode 100644 experiments/proto/archive/loops/hrtimer-compiled-steps/summary.csv
- `proto-hrtimer-compiled-steps-20261011/attempt-3/3-ir.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-hrtimer-compiled-steps-20261011/attempt-1/shape-build.log.gz`: 1 error generated.
- `proto-hrtimer-compiled-steps-20261011/attempt-1/run.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 210 regular files and read 131 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-hrtimer-compiled-steps-20261011/publication-files.json.gz: scalar docs/lessons/loop-caps-short-io.md too large for a key-data record
- proto-hrtimer-compiled-steps-20261011/attempt-3/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-compiled-steps-20261011/attempt-3/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-compiled-steps-20261011/attempt-3/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-compiled-steps-20261011/attempt-3/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-compiled-steps-20261011/attempt-3/native/permanent-odd.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-compiled-steps-20261011/attempt-2/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-compiled-steps-20261011/attempt-2/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-hrtimer-compiled-steps-20261011.tar.gz.001.csv](proto-hrtimer-compiled-steps-20261011.tar.gz.001.csv).
