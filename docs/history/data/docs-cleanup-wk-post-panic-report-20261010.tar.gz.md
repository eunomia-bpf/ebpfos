# docs-cleanup-wk-post-panic-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-wk-post-panic-report-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is docs cleanup wk post panic report 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). Losses: 58 typed CPU/context storage, one BPF stack (U). Eight formerly admitted/five closed fail compilation; full admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).
- `current-report.md`: Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). Losses: 58 typed CPU/context storage, one BPF stack (U). Eight admitted/five closed compile failures; full verdicts pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).
- `original-report.md`: Completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). Attribution unavailable; all-eBPF boot/BusyBox untested.
- `original-report.md`: Ready checkpoint: **1,854/7,810 originals own-body admitted**; cohort delta -2 (12 gained/14 lost): nine own-body stops (eight offset rejections/one without terminating diagnostic), five unmeasured. Seven auxiliary loads: six admitted. 7,305 reused raw verdicts plus 512 new KVM records; 7,782 reusable, 35 saturated logs uncached. Remaining overlap loads await full batch. [Summary/audit](../../results/wk-ready-stock-20261010/summary.json.gz), [named losses](../../results/wk-ready-stock-20261010/cohort-losses.json.gz). Full delta pending.
- `references.txt`: docs/lessons/partial-stock-cohort-scope.md:11:[d201500e](https://github.com/eunomia-bpf/ebpfos/commit/d201500e) corrected M2's description from active compilation-only results to active partial results, retaining its completed stock coverage. Evidence: `results/wk-early-stock-20261010T0144/summary.json.gz`, [WK report](../../experiments/wk-whole-kernel/STATUS.md), [M2 report](../../experiments/m2-busybox-set/STATUS.md), and [retained WK rounds](../history/2026-10-10-wk-whole-kernel-rounds.md). The lessons lane read the compressed summary; it did not rerun the loads.
- `references.txt`: docs/lessons/verifier-driver-budget-before-root.md:7:The completed WK `20261009T212020Z` report retained one own-admission loss, `bpf_prog_ksym_find`, with a 15-instruction compiled body. Its driver reached the stock 8,193-jump limit before that body, so the function was unmeasured and no closure loss was reported. The 2026-10-10 [76df28b5 correction](https://github.com/eunomia-bpf/ebpfos/commit/76df28b5) identified the unmeasured loss; [retained WK rounds](../history/2026-10-10-wk-whole-kernel-rounds.md) and `results/wk-20261009T212020Z/summary.json.gz` preserve the scope. [WK's report at 71eb9723](https://github.com/eunomia-bpf/eb
- `checks.json`: rule_table_row_count_unchanged=true

The extract contains 29 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-wk-post-panic-report-20261010.tar.gz.001.csv](docs-cleanup-wk-post-panic-report-20261010.tar.gz.001.csv).
