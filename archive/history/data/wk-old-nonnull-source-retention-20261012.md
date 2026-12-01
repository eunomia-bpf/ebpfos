# wk-old-nonnull-source-retention-20261012

Recorded 2026-10-10 from `results/wk-old-nonnull-source-retention-20261012`. Run date 2026-10-12 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-old-nonnull-source-retention-20261012.md](../../../docs/history/wk-runs/wk-old-nonnull-source-retention-20261012.md):

> # Older nonnull guest retains images and SDK inputs while source copies retire
>
> Raw: `results/wk-old-nonnull-source-retention-20261012/`. CSV extract.
>
> The `.build/u-image-nonnull/source` tree contains 58,351 selected files/links occupying 948,260,864 allocated bytes. Each selected body/link matches its committed blob at `823c942741abd813969c0b53986da811f4a77a28`. Selection excludes kernel-specific code, tools, all headers/include paths, source-root files and every image/build output. Equality identifies only selected paths, not the complete private tree.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-old-nonnull-source-retention-20261012.001.csv](wk-old-nonnull-source-retention-20261012.001.csv).
