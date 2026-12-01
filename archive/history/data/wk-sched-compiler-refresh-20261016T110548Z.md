# wk-sched-compiler-refresh-20261016T110548Z

Recorded 2026-10-10 from `results/wk-sched-compiler-refresh-20261016T110548Z`. Run date 2026-10-16T11:05:48Z (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-runtime-progress-20261015/ev267-readback.md](../../../docs/history/wk-runs/wk-runtime-progress-20261015/ev267-readback.md):

> WK independently reruns frozen ad988a22d cohort_report.py and budget_report.py over primary results/ev-eval-20261016-11/. **All14 CSV tables reproduce byte-for-byte**; table controls, key counts. The prior recovered-entry table is frozen from the same commit rather than read from a mutable checkout. The557 actually consumed compressed files, frozen readers and prior table are kept without recompressing their contents under results/wk-sched-compiler-refresh-20261016T110548Z/ev267-readback/read-inputs.zip; reader.py.gz,replay.json.gz and summary.json.gz retain the executed readback. This adds0 compiler/KVM calls or new timing samples.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-sched-compiler-refresh-20261016T110548Z.001.csv](wk-sched-compiler-refresh-20261016T110548Z.001.csv).
