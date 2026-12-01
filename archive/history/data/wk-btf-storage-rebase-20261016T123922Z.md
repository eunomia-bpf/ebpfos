# wk-btf-storage-rebase-20261016T123922Z

Recorded 2026-10-10 from `results/wk-btf-storage-rebase-20261016T123922Z`. Run date 2026-10-16T12:39:22Z (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-btf-storage-rebase-20261016T123922Z-handoff.md](../../../docs/history/wk-runs/wk-btf-storage-rebase-20261016T123922Z-handoff.md):

> Queued verified image9d510de9c0eb for the next scheduler827 and BusyBox1012 successors after the image boot/coordinate analysis and all five CSV/analysis extracts are pushed. The sole active full run and both scoped runs keep their pins. Handoff counts. Only the idle scheduler observer reloads its in-memory state; all six active/controller/waiter process start times match. The BusyBox waiter reads its updated request only after its current result is audited, published and its generated intermediates retired. Relevant committed compiler changes coalesce at launch. Zero duplicate batches, new admissions, links or timings are added here.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-btf-storage-rebase-20261016T123922Z.001.csv](wk-btf-storage-rebase-20261016T123922Z.001.csv).
