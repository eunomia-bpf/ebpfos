# wk-busybox-open-20261014.tar.gz

Recorded 2026-10-10 from `results/wk-busybox-open-20261014.tar.gz`. Run date 2026-10-14 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/wk-busybox-open/README.md](../../../experiments/wk-busybox-open/README.md):

> Raw host evidence: `results/wk-busybox-open-20261014/`, including `edges.tsv.gz`, `native-root-source.tsv.gz`, `baseline-definition.json.gz`, `generated-definition.json.gz`, `boundary-calculation.json.gz`, and compressed controls/readback. The census reads the completed prepared IR directly from its consumed-byte cache (`7959f582781f`) and uses the unchanged pinned canonical IR for three trace bodies already imported native in that preparation: `__ns_ref_active_get`, `__ns_ref_active_put`, `current_save_fsgs`. It never copies canonical IR, BTF or images. The latter body's original direct call adds `__rdgsbase_inactive`, making 1,480 rather than the initial 1,479 candidates.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-busybox-open-20261014.tar.gz.001.csv](wk-busybox-open-20261014.tar.gz.001.csv).
