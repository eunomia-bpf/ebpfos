# wk-cache-hash-lock-20261010

Recorded 2026-10-10 from `results/wk-cache-hash-lock-20261010`. Run date 2026-10-10 (name); lane WK; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-cache-controls.md](../../../docs/history/2026-10-10-wk-cache-controls.md):

> `results/wk-cache-hash-lock-20261010/` ran a host concurrency regression:
> the retained global-lock implementation failed one assertion, while the
> independent-input implementation passed. This establishes concurrent reads
> and exact digest reuse, not a whole-image speedup or Linux execution.

Recorded command/input/tool observations:

- Link target: `WK raw excluded from inspection and cleanup; use its committed lane report` (target bytes were not followed).

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations; raw is retained for further review:

- No regular raw files available in this entry; link targets were not followed.

CSV extracts: [wk-cache-hash-lock-20261010.001.csv](wk-cache-hash-lock-20261010.001.csv).
