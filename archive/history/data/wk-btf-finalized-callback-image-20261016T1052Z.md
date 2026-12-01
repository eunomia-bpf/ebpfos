# wk-btf-finalized-callback-image-20261016T1052Z

Recorded 2026-10-10 from `results/wk-btf-finalized-callback-image-20261016T1052Z`. Run date 2026-10-16 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-btf-finalized-callback-image-20261016T1052Z-retirement.md](../../../docs/history/wk-runs/wk-btf-finalized-callback-image-20261016T1052Z-retirement.md):

> Removed published7370-ID raw outputs and20 completed7371-ID scratch paths (215228416 allocated bytes); retained three image trees because current/queued scopes and SC’s derived-image configuration still need them. Removed paths/bytes. Both matching-image analyses and key CSVs matched origin/main before removal; newer registration is pushed7ad3f10de. SC process981640 was observed relinking against the7370-ID ELF and kernel headers; its current derived image still configures those header paths, so that shared build stays in place. The initial cleanup attempt stopped before any mutation when it observed those real readers; its reader and the observed process/file list remain in the newer raw run. The obsolete7370-ID raw directory is not an input to SC.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-btf-finalized-callback-image-20261016T1052Z.001.csv](wk-btf-finalized-callback-image-20261016T1052Z.001.csv).
