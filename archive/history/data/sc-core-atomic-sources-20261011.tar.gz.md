# sc-core-atomic-sources-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-atomic-sources-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CORE-ATOMIC-SOURCES-20261011.md](../../archive/experiments/sc-static-calls/CORE-ATOMIC-SOURCES-20261011.md):

> Key CSV. Raw:
> `results/sc-core-atomic-sources-20261011/`, retained as
> `results/sc-core-atomic-sources-20261011.tar.gz`: frozen C++ sources, commands,
> query/verification output, saved WK ranks and the initial diagnostic build
> failure (missing `ModuleSlotTracker.h`), corrected before the successful query.
> Canonical IR/BTF and descriptor image `675d31bd1` are referenced in place.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `results/sc-core-atomic-sources-20261011/checks.json`: counts.selected_core_bodies=12
- `results/sc-core-atomic-sources-20261011/checks.json`: counts.instructions_after_existing_image_preparation=5682
- `results/sc-core-atomic-sources-20261011/checks.json`: counts.mc_read_write_sites=71
- `results/sc-core-atomic-sources-20261011/retention-manifest.json`: results/sc-core-atomic-sources-20261011/source/tools/componentizer/sections/pass.cpp.sha256=8568c6a29887add3cefe8b8897c4be32bcd8f6a334d7e0f52a01c5442b18c8a3
- `results/sc-core-atomic-sources-20261011/retention-manifest.json`: results/sc-core-atomic-sources-20261011/source/tools/componentizer/static_calls/pass.cpp.size=134024
- `results/sc-core-atomic-sources-20261011/retention-manifest.json`: results/sc-core-atomic-sources-20261011/source/tools/componentizer/static_calls/pass.cpp.sha256=39c7c8615a16baeda3f82f36fbaca064c660dcfc389a0285742aa9dbbd0b4947

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 736 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-atomic-sources-20261011.tar.gz.001.csv](sc-core-atomic-sources-20261011.tar.gz.001.csv).
