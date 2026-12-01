# sc-scheduler-type-flow-20261015

Recorded 2026-10-10 from `results/sc-scheduler-type-flow-20261015`. Run date 2026-10-15 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/SCHEDULER-VALUE-TYPES-20261015.md](../../archive/experiments/sc-static-calls/SCHEDULER-VALUE-TYPES-20261015.md):

> P: 59 dispatch + 32 reference requests,
> declarations. Only two dispatch types are
> new; their per-entry stock/native choices
> retain the preceding exact-semantics comparison. No entries are registered here.
> Counts,
> every group site.
> Raw: `results/sc-scheduler-type-flow-20261015/evidence.tar.gz` (frozen C++, failed
> and passing controls, commands, original source slices, generated IR/object/BTF).
> Canonical inputs borrowed unchanged (`d391012a6ba4` / `2148e80a7b61`), LLVM 18.1.3,
> pahole 1.25. No verifier, KOperation or runtime dispatch change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-scheduler-type-flow-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-VALUE-TYPES-20261015-counts.csv.mode=100644
- `sc-scheduler-type-flow-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-VALUE-TYPES-20261015-counts.csv.oid=bdb0bff7911b8cd040328c0b36046b34b7036c6e
- `sc-scheduler-type-flow-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-VALUE-TYPES-20261015-counts.csv.sha256=9dc69b378653eb870f7eaa98f712a431270c09f258a3c563d1791c41fbfd7ff5

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-scheduler-type-flow-20261015.001.csv](sc-scheduler-type-flow-20261015.001.csv).
