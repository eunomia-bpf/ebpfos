# wk-newly-compiled-stock-20261010

Recorded 2026-10-10 from `results/wk-newly-compiled-stock-20261010`. Run date 2026-10-10 (name); workstream WK; stored allocation 536,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-whole-kernel-rounds.md](../../../docs/history/2026-10-10-wk-whole-kernel-rounds.md):

> Early stock checkpoint: **115/512 selected originals own-body admitted** in 248.930s; six gained/nine lost versus `212020` in this cohort (six own CPU-offset rejections; three unmeasured). 494 raw verdicts reusable; 18 saturated 8-MiB logs stay uncached. Full admission/closure delta remains pending. Checkpoint. Three further compilation gains remain unmeasured: `arg_track_join`/`__free_by_rcu` reach uncompiled dependencies and lack compiled callee bodies in their open load groups; `clear_stack_for_all_offs` stops at a callee return-ABI error with a saturated log. Two additional raw verdicts reusable. Rows/causes/blockers.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-newly-compiled-stock-20261010.001.csv](wk-newly-compiled-stock-20261010.001.csv).
