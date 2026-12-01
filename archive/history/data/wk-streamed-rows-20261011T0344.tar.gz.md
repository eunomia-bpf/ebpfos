# wk-streamed-rows-20261011T0344.tar.gz

Recorded 2026-10-10 from `results/wk-streamed-rows-20261011T0344.tar.gz`. Run date 2026-10-11 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-streamed-rows-20261011T0344.md](../../../docs/history/wk-runs/wk-streamed-rows-20261011T0344.md):

> # WK: stream the first per-function table into gzip
>
> Raw: `results/wk-streamed-rows-20261011T0344/`; key CSV. This is a host diagnostic over the already published `results/wk-20261011T002309Z/per-function.jsonl.gz`, not a new compiler or verifier run.
>
> The first table in `finish_run` previously joined every serialized original row and encoded that complete string before compression. The writer now serializes and compresses one row at a time. It preserves row order, all named subprogram evidence, actual errors and the complete dependency arrays; cache recipes, generated objects, verifier semantics and budgets are unchanged. The later report writer already streams rows.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-streamed-rows-20261011T0344.tar.gz.001.csv](wk-streamed-rows-20261011T0344.tar.gz.001.csv).
