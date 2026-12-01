# wk-cache-preparation-controls-20261010.tar.gz

Recorded 2026-10-10 from `results/wk-cache-preparation-controls-20261010.tar.gz`. Run date 2026-10-10 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/2026-10-10-wk-whole-kernel-rounds.md](../../../docs/history/2026-10-10-wk-whole-kernel-rounds.md):

> **Open:** missing bodies/bindings/open edges; all-eBPF execution; single-rule whole-image timing. Completed diagnostics. Per-CPU owner labels corrected to U; measured counts unchanged. P9 cache: 70 tests pass; active compilation complete, load preparation active. Single-pass timing follows with compilation/preparation/verdict/audit phases. Rebuildable compressed cache uses host scratch; raw stays on shared disk. Two-function KVM timing: cold 1.864s, warm 0.009s (bounded control). 12 unchanged load preparations: 1.584s; exact ELF matches, zero compiler/KVM calls (bounded). WK is the sole full-run owner.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-cache-preparation-controls-20261010.tar.gz.001.csv](wk-cache-preparation-controls-20261010.tar.gz.001.csv).
