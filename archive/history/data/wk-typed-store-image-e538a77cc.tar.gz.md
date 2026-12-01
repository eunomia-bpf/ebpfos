# wk-typed-store-image-e538a77cc.tar.gz

Recorded 2026-10-10 from `results/wk-typed-store-image-e538a77cc.tar.gz`. Run date 2026-10-12T14:30:07.633910+00:00 (raw mtime (run date unknown)); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-typed-store-image-e538a77cc-link-threads.md](../../../docs/history/wk-runs/wk-typed-store-image-e538a77cc-link-threads.md):

> # WK pinned-image linker scheduling and companion-tool repair
>
> Raw: `results/wk-typed-store-image-e538a77cc/link-thread-control/`. Key CSV.
>
> The committed-source build uses canonical Full LTO and two Make jobs. LLD 18's actual help says its default uses all hardware threads; Make jobs do not set an LLD bound. The sized-buffer image record retains a prior LTO exit 137 and successful one-worker retry, without per-PID OOM attribution. The generic image builder now records `--link-threads` (default one), passing `LD=ld.lld-18 --threads=1`. This changes host scheduling, no kernel source rule or verifier budget.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-typed-store-image-e538a77cc.tar.gz.001.csv](wk-typed-store-image-e538a77cc.tar.gz.001.csv).
