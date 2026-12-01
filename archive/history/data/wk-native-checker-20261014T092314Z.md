# wk-native-checker-20261014T092314Z

Recorded 2026-10-10 from `results/wk-native-checker-20261014T092314Z`. Run date 2026-10-14T09:23:14Z (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-native-checker-20261014T092314Z.md](../../../docs/history/wk-runs/wk-native-checker-20261014T092314Z.md):

> New image **`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`**, BTF-bearing ELF
> `bfa8c9a99cbd7713d50b799860a41dc050e7b41d57a94b84b112f2fabcce1d47`, retains P's latest native ABI definition/exports and
> replaces only the generic verifier object with committed kernel `215e4ffe8`.
> The source bytes match that pin. Linux's ordinary link/BTF/boot tools built
> the image; canonical IR, BTF and images were borrowed in place. Configuration
> delta is empty; four guest CPUs, 4,096 MiB and verifier budgets stay unchanged.
> Key inputs/results. Raw: `results/wk-native-checker-20261014T092314Z/`.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-native-checker-20261014T092314Z.001.csv](wk-native-checker-20261014T092314Z.001.csv).
