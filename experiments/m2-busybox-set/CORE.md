# Common core — 2026-10-10

**Completed WK `132432` records a minimal lock-dependent set of 2,051 nodes: 1,928 image functions and 123 other nodes. Every member is reached by 14,345/21,462 image roots (66.84%).** This ranks dependencies; it does not predict admission.

Input: `results/wk-20261010T132432Z/functions.tsv.gz`. Saved prior image membership supplies 21,462 roots, including absent bodies. Canonical IR/BTF/images were not copied. Each root counts once through cycles and repeated paths.

| Function / group | Known image closures reaching it |
| --- | ---: |
| `native_sched_clock` | 14,348 |
| `sched_clock` | 14,345 |
| `strcmp` / `strlen` | 14,461 / 14,443 |
| `xas_start` / `xas_load` | 14,357 / 14,355 |
| `bpf_trace_run2` / `bpf_trace_run1` | 14,345 / 14,345 |
| `_raw_spin_unlock` / `_raw_spin_unlock_irqrestore` | 14,345 / 14,345 |
| `_raw_spin_lock` / `schedule` | 14,345 / 14,345 |
| `_printk` / `vprintk_emit` | 14,345 / 14,345 |
| `__kmalloc_noprof` / `kmem_cache_alloc_noprof` | 14,345 / 14,345 |

The lock, schedule, printing and allocation families share a 1,501-function dependency cycle. Closing its recorded dependencies requires the entire 2,051-node set. Missing targets can enlarge it. Highly reached leaves alone do not admit callers with other rejected dependencies.

**Open obligations:** 335 core bodies have unresolved indirect sites and 1,202 have assembly sites (overlapping). 103 nodes lack recorded bodies, including bindings and `copy_mc_enhanced_fast_string` / `__switch_to_asm`; no historical targets are injected. Assembly-site presence is not a lowering failure.

Completed prior-plugin replay `155611` has the identical graph and unchanged core counts: 73 admitted / 59 closed. All seven names with changed admission/closure verdicts are outside this core. [WK comparison/CSV](../../docs/history/wk-runs/wk-20261010T155611Z-delta.md) retains the six admission gains and `tk_xtime_add` loss; canonical baseline remains `132432`.

Completed WK `162136` joins 1,926 measured frozen image members: 782 compiled, 73 admitted, 59 closed. [Current verdict CSV](CORE-162136-verdicts.csv) retains original/auxiliary scope and absent rows; current closure flags come from WK's full graph, without reranking this frozen membership. [STATUS](STATUS.md) joins named stock outcomes.

Completed `162136` adds six admissions and three closures, all outside this frozen core. Its [audited delta/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-delta.md) confirms these names; active [WK `181917` compilation/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-compiler-checkpoint.md) changes source obligations. [Selected stock feedback/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-early-ready-stock.md) admits/closes three bodies, with two gains, outside these completed totals. Frozen CORE is not reranked. [WK analysis/CSV](../../docs/history/wk-runs/wk-20261010T162136Z.md) supplies the full result. Its parent RTC entry remains unchecked; the [separate sizing repair/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-driver-sret-storage.md) admits/closes both RTC bodies with unchanged Linux instructions and is not added to parent totals.

[Core CSV](CORE-132432.csv) preserves membership, reach and obstruction fields; [historical counts CSV](STATUS-132432-counts.csv) retains graph measurements; [current counts](STATUS-162136-counts.csv) retain the verdict join. [WK analysis/CSV](../../docs/history/wk-runs/wk-20261010T132432Z.md) records the source batch. [Previous core](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#core-and-status-before-completed-wk-132432-join) preserves the prior graph.

SCC reach bitsets agree with independent traversal of 31 actual image roots. No execution or semantic equivalence follows from these report checks.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| M2 saved graph/verdict join; no compiler change | 0 | Independent report traversal and WK count agreement; no new execution |
