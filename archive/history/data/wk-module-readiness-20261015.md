# wk-module-readiness-20261015

Recorded 2026-10-10 from `results/wk-module-readiness-20261015`. Run date 2026-10-15 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-module-readiness-20261015/analysis.md](../../../docs/history/wk-runs/wk-module-readiness-20261015/analysis.md):

> Read-only source census: `results/wk-module-readiness-20261015/source-inventory.jsonl.gz`; exact host recipe and constructor refusal/control: `inventory-command.json.gz`, `json-constructor-control.json.gz`; compact saved verdict readbacks and final ranking alongside. Source input is borrowed `/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. Measured verdict sources: completed full analysis, `results/wk-20261013T221458Z/per-function.jsonl.gz`; latest completed open analysis, `results/wk-busybox-open-scope-20261015T003254Z/per-function.jsonl.gz`. Runtime source: `experiments/m2-busybox-set/canonical-executed.tsv` (1,012 names), originally measured in KVM. Each CSV is below 1 MB. No kernel/verifier rule, native set, limits, active inputs or admission flag changes. The small host-reader build is deleted after this analysis and extracts are pushed.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-module-readiness-20261015.001.csv](wk-module-readiness-20261015.001.csv).
