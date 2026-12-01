# proto-bitmap-loop-step-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-bitmap-loop-step-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/bitmap-loop-step/README.md](../../../experiments/proto/bitmap-loop-step/README.md):

> **What it teaches.** A quantum is a return to a caller that retains progress,
> not a source completion. An eight-byte scalar cursor excludes the original
> arguments and their lifetime. The new finite body does not by itself admit a
> compiled re-entry runtime or establish bitmap bounds, pointer authority,
> concurrent mutation semantics or whole-source admission.
>
> Case data, BTF, named checks,
> shapes, guests, selected WK row.
> Raw: `results/proto-bitmap-loop-step-20261011/` (compressed and retained).
>
> ```sh
> python3 experiments/proto/bitmap-loop-step/run.py --out results/<fresh-run>
> python3 experiments/proto/bitmap-loop-step/extract.py --raw results/<fresh-run>
> ```

Recorded command/input/tool observations:

- `proto-bitmap-loop-step-20261011/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-loop-step-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-bitmap-loop-step-20261011/attempt-3/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-bitmap-loop-step-20261011/attempt-3/wk-row.json.gz`: failed_subprogram=null
- `proto-bitmap-loop-step-20261011/attempt-3/runner.log.gz`: RuntimeError: native-4-cut: inlinable function call in a function with debug info must have a !dbg location
- `proto-bitmap-loop-step-20261011/attempt-3/cache-record.json.gz`: row.admitted=false
- `proto-bitmap-loop-step-20261011/attempt-3/wk-row.json.gz`: admitted=false
- `proto-bitmap-loop-step-20261011/extract.log.gz`: "verdict": "admitted",
- `proto-bitmap-loop-step-20261011/extract.log.gz`: "processed": 143,
- `proto-bitmap-loop-step-20261011/extract.log.gz`: "processed": 263,

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 176 regular files and read 112 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-bitmap-loop-step-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-loop-step-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-loop-step-20261011/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-loop-step-20261011/publication.json.gz: scalar experiments/proto/bitmap-loop-step/cases.csv too large for a key-data record
- proto-bitmap-loop-step-20261011/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-loop-step-20261011/native/0.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-loop-step-20261011/native/argument-record.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-bitmap-loop-step-20261011.tar.gz.001.csv](proto-bitmap-loop-step-20261011.tar.gz.001.csv).
