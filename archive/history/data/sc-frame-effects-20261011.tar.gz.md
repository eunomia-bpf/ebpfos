# sc-frame-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-frame-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/FRAME-EFFECTS-20261011.md](../../archive/experiments/sc-static-calls/FRAME-EFFECTS-20261011.md):

> Key CSV. Raw:
> `results/sc-frame-effects-20261011.tar.gz` (frozen paired sources, scoped queries,
> saved WK rows, actual source descriptors, compiler/control logs, initial failed
> byte-equality checks and text comparisons, final assertions and build outputs).
> Canonical IR/BTF/images are read in place; no full-image batch or closure fixture.

Recorded command/input/tool observations:

- `sc-frame-effects-20261011/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-frame-effects-20261011/documents-before/docs/lessons/binding-lookup-interned-metadata-kind.md`: The static-call control first failed its byte-identical discovery assertion.
- `sc-frame-effects-20261011/documents-before/docs/lessons/indirect-callx.md`: The [2026-10-03 I dispatch record](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), Steps 1–3, predates the later SC diagnosis: twelve canonical first failures were already `callx`. Dispatch removed them, but Step 1 admitted none of those twelve; later target ABI packing exposed another ordering defect, repaired by dispatching before packing. The 999-root sets included 60,770 candidate edges and a maximum 1,368-member open signature. These were static candidates, not executed or proven reachable targets. Raw: `results/i-indirect-20261003/step{1,2,3}/`; native candidate routes were subsequently retired.
- `sc-frame-effects-20261011/after.jsonl`: source_lines.1.writers[0].reason=opaque_call_memory_effect
- `sc-frame-effects-20261011/after.jsonl`: source_lines.1.writers[1].reason=opaque_call_memory_effect
- `sc-frame-effects-20261011/after.jsonl`: source_lines.1.writers[2].reason=opaque_call_memory_effect
- `sc-frame-effects-20261011/retention-manifest.json`: sc-frame-effects-20261011/start-status.txt.source=/workspaces/repository/results/sc-frame-effects-20261011/start-status.txt
- `sc-frame-effects-20261011/retention-manifest.json`: sc-frame-effects-20261011/start-status.txt.bytes=1318
- `sc-frame-effects-20261011/retention-manifest.json`: sc-frame-effects-20261011/start-status.txt.sha256=18ca33777767b6284956718469c8cb12cb169c9879632f321ab351459f0d65fc

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,085 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-frame-effects-20261011/publication/archive/experiments/sc-static-calls/frame-effects-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-frame-effects-20261011.tar.gz.001.csv](sc-frame-effects-20261011.tar.gz.001.csv), [sc-frame-effects-20261011.tar.gz.002.csv](sc-frame-effects-20261011.tar.gz.002.csv).
