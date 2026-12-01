# wk-guest-refresh-20261011T023615Z.tar.gz

Recorded 2026-10-10 from `results/wk-guest-refresh-20261011T023615Z.tar.gz`. Run date 2026-10-11T02:36:15Z (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-guest-refresh-20261011T023615Z.md](../../../docs/history/wk-runs/wk-guest-refresh-20261011T023615Z.md):

> # Refresh L1 descriptors after the current timing comparison
>
> Raw: `results/wk-guest-refresh-20261011T023615Z/`. CSV extract. `control.py.gz`, `control-result.json.gz`, saved runner/build/handoff sources and `host-tests.log.gz` retain this host control.
>
> U's newly pushed `0a490e24d` per-CPU descriptors are included in pushed parent pin `675d31bd142f281315f74a6dde133548b4b98e2c`, together with P's cache-control KOperations. Its focused image includes concurrent edits, so WK will build the committed archive with the same canonical configuration and LLVM/pahole recipe. This control has not built that image or run a guest. The active baseline remains on `094d11884` and must finish its current comparison first.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-guest-refresh-20261011T023615Z.tar.gz.001.csv](wk-guest-refresh-20261011T023615Z.tar.gz.001.csv).
