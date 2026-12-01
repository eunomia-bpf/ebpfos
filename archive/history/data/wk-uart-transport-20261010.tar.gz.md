# wk-uart-transport-20261010.tar.gz

Recorded 2026-10-10 from `results/wk-uart-transport-20261010.tar.gz`. Run date 2026-10-10 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/2026-10-10-wk-cache-controls.md](../../../docs/history/2026-10-10-wk-cache-controls.md):

> `results/wk-uart-transport-20261010/` ran two actual KVM UART transport
> controls using the canonical image, four CPUs, 512 MiB memory and the same
> 262,144 payload bytes. The default 115,200 baudbase transported the payload
> in 25.402 seconds, versus 36.808 seconds at 1,843,200. Both decoded payloads
> matched. A prior automatic serial-routing attempt timed out and remains
> compressed beside the successful explicit-stdio controls. No BPF load or
> entry ran; the measurement did not justify changing the batch's serial clock.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-uart-transport-20261010.tar.gz.001.csv](wk-uart-transport-20261010.tar.gz.001.csv).
