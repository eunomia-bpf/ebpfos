# wk-uart-transport-20261010

Recorded 2026-10-10 from `results/wk-uart-transport-20261010`. Run date 2026-10-10 (name); workstream WK; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/uart-clock-transport-control.md](../../../docs/lessons/uart-clock-transport-control.md):

> The first attempt with the global property and automatic serial routing produced only QEMU monitor output; no guest payload reached stdout before the 120-second timeout. Explicit `-serial stdio -monitor none` delivered the complete payload in both subsequent controls. Default-clock transfer took 25.402 seconds (26.622 including startup/cleanup); the higher-clock transfer took 36.808 seconds (53.278 total). Both decoded to the same exact 262,144 bytes. Results, executed control, initial failed control, and compressed serials alongside them retain the evidence. Generated control units were deleted; no canonical asset was copied.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-uart-transport-20261010.001.csv](wk-uart-transport-20261010.001.csv).
