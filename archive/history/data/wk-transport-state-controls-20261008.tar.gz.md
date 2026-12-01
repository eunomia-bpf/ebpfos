# wk-transport-state-controls-20261008.tar.gz

Recorded 2026-10-10 from `results/wk-transport-state-controls-20261008.tar.gz`. Run date 2026-10-08 (name); workstream WK; stored allocation 32,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-whole-kernel-rounds.md](../../../docs/history/2026-10-10-wk-whole-kernel-rounds.md):

> The guest leaves shutdown to the host after sending `WK_COMPLETE`. Canonical
> poweroff could interleave printk into the archive or halt before queued serial
> bytes drained. `--resume-verification results/wk-<UTC>` preserves interrupted
> streams, recovers complete records and repeats only loads missing records.
> Three bitmap loaders were killed before writing their result in the canonical
> whole-image run. Complete records in those guest archives remain usable;
> missing records are retried in individual guests with the same
> image, real compiled bodies and stock verifier limits. Original partial
> archives and loader output remain compressed. A missing result never becomes
> a verifier rejection or an admission. Verification recovery also applies
> completed-run cleanup and retention.
> The five KVM controls also pass with this transport and state repair
> (`results/wk-transport-state-controls-20261008/`).

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-transport-state-controls-20261008.tar.gz.001.csv](wk-transport-state-controls-20261008.tar.gz.001.csv).
