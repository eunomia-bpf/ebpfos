# wk-sched-compiler-refresh-20261016T134827Z

Recorded 2026-10-10 from `results/wk-sched-compiler-refresh-20261016T134827Z`. Run date 2026-10-16T13:48:27Z (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-compiler-refresh-20261016T134827Z/sched-compile/analysis.md](../../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T134827Z/sched-compile/analysis.md):

> Raw: `results/wk-sched-compiler-refresh-20261016T134827Z/sched/root-compile-checkpoint.json.gz` and the adjacent compressed compiler logs. This extractor adds zero compiler/KVM calls and copies no canonical input. The existing whole-image and scoped batches continue. The snapshot predates verifier joining, so it does not infer admission, closure, real-entry execution, or per-call costs. The dependency row is explicitly pending rather than zero.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-sched-compiler-refresh-20261016T134827Z.001.csv](wk-sched-compiler-refresh-20261016T134827Z.001.csv).
