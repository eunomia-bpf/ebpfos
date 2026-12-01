# wk-cache

Recorded 2026-10-10 from `results/wk-cache`. Run date 2026-10-10T00:47:23.657248+00:00 (raw mtime (run date unknown)); workstream WK; stored allocation 745,914,368 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/wk-whole-kernel/README.md](../../../experiments/wk-whole-kernel/README.md):

> P9 stores compressed generated blobs in `results/wk-cache/blobs`; this directory
> may link to `/var/tmp/ebpfos-wk-cache/blobs` on the larger host filesystem.
> Measurement tables and raw compiler/KVM records remain under `results/` on
> the workspace volume. Host scratch is rebuildable: if its backing disappears,
> compile/extraction records with missing outputs become cache misses. Complete
> raw stock verdict records retain their exact loaded-object keys and evidence.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-cache.001.csv](wk-cache.001.csv).
