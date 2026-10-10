# docs-cleanup-wk-cluster-recovery-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-wk-cluster-recovery-report-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-whole-kernel-rounds.md](../../../docs/history/2026-10-10-wk-whole-kernel-rounds.md):

> **Open:** bodies/bindings/edges, all-eBPF execution, per-rule timing. Completed diagnostics. P9: 71 tests pass; raw-row clusters recovered from retained evidence, no loads; compilation complete, preparation active. Timing: compilation/preparation/verdict/audit. Compressed rebuildable cache in host scratch; raw on shared disk. Two-function KVM: cold 1.864s, warm 0.009s (bounded). 12 unchanged load preparations: 1.584s, identical ELF, zero compiler/KVM calls (bounded). WK alone runs full batches.
>
> Full report and rounds. Preservation audit.
>
>
> ## Post-panic preparation report before condensation

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). 58 losses require typed CPU/context storage (U); one exceeds BPF stack (U). Eight formerly admitted/five formerly closed now fail compilation; full stock admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).
- `original-report.md`: | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
- `original-report.md`: Last completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). Per-rule attribution unavailable; all-eBPF boot/BusyBox untested.
- `original-report.md`: Early stock checkpoint: **115/512 selected originals own-body admitted** in 248.930s; six gained/nine lost versus `212020` in this cohort (six own CPU-offset rejections; three unmeasured). 494 raw verdicts reusable; 18 saturated 8-MiB logs stay uncached. Full admission/closure delta remains pending. [Checkpoint](../../results/wk-early-stock-20261010T0144/summary.json.gz). Three compilation gains unmeasured: `arg_track_join`/`__free_by_rcu` lack compiled dependencies in open load groups; `clear_stack_for_all_offs` hits a callee return-ABI error, log saturated. Two more raw verdicts reusable. [Rows/causes/blockers](../../results/wk-ne
- `references.txt`: docs/lessons/missing-load-group-bodies.md:9:`clear_stack_for_all_offs` emitted 320 slots but was not checked after a different global's return-ABI error in a saturated log. Two complete raw verdicts were reusable; the transient log-capacity result remained uncached. Evidence: `results/wk-newly-compiled-stock-20261010/summary.json.gz`, including its explicit `load_scope_note`, and [WK report](../../experiments/wk-whole-kernel/STATUS.md). No placeholder bodies or execution were used.
- `references.txt`: docs/lessons/partial-stock-cohort-scope.md:9:[d201500e](https://github.com/eunomia-bpf/ebpfos/commit/d201500e) corrected M2's description from active compilation-only results to active partial results, retaining its completed stock coverage. Evidence: `results/wk-early-stock-20261010T0144/summary.json.gz`, [WK report](../../experiments/wk-whole-kernel/STATUS.md), [M2 report](../../experiments/m2-busybox-set/STATUS.md), and [retained WK rounds](../history/2026-10-10-wk-whole-kernel-rounds.md). The lessons lane read the compressed summary; it did not rerun the loads.
- `checks.json`: rule_table_row_count_unchanged=true

The extract contains 28 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-wk-cluster-recovery-report-20261010.tar.gz.001.csv](docs-cleanup-wk-cluster-recovery-report-20261010.tar.gz.001.csv).
