# Common core — 2026-10-10

**Completed WK `110731` records a minimal lock-dependent set of 2,046 nodes: 1,923 image functions and 123 other nodes. Every member is reached by 13,678/21,462 image roots (63.73%).** This ranks dependencies; it does not predict admission.

Input: `results/wk-20261010T110731Z/functions.tsv.gz`. Saved prior image membership supplies 21,462 roots, including absent bodies. Canonical IR/BTF/images were not copied. Each root counts once through cycles and repeated paths.

| Function / group | Known image closures reaching it |
| --- | ---: |
| `native_sched_clock` | 13,977 |
| `sched_clock` | 13,955 |
| `strcmp` / `strlen` | 13,802 / 13,784 |
| `xas_start` / `xas_load` | 13,745 / 13,742 |
| `bpf_trace_run2` / `bpf_trace_run1` | 13,738 / 13,737 |
| `_raw_spin_unlock` / `_raw_spin_unlock_irqrestore` | 13,690 / 13,684 |
| `_raw_spin_lock` / `schedule` | 13,678 / 13,678 |
| `_printk` / `vprintk_emit` | 13,678 / 13,678 |
| `__kmalloc_noprof` / `kmem_cache_alloc_noprof` | 13,678 / 13,678 |

The lock, schedule, printing and allocation families share a 1,193-function dependency cycle. Closing its recorded dependencies requires the entire 2,046-node set. Missing targets can enlarge it. Highly reached leaves alone do not admit callers with other rejected dependencies.

**Open obligations:** 335 core bodies have unresolved indirect sites and 1,199 have assembly sites (overlapping). 103 nodes lack recorded bodies, including bindings and `copy_mc_enhanced_fast_string` / `__switch_to_asm`; no historical targets are injected. Assembly-site presence is not a lowering failure.

The new preparation graph removes five preemption scheduling/thunk names from this core set; [changed functions CSV](STATUS-110731-changes.csv) preserves their names. These graph changes do not establish source removal, a per-rule gain or BusyBox call frequency.

Active `132432` [ready-object feedback/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md) covers a selected cohort. Its full-image graph/admission join remains pending; the core measurements below retain completed `110731`.

Core own-body admission remains 72; closure-complete remains 58, over this graph's 1,923 image members. [STATUS](STATUS.md) joins named stock outcomes.

[Core CSV](CORE-110731.csv) preserves membership, reach and obstruction fields; [counts CSV](STATUS-110731-counts.csv) includes graph measurements. [WK analysis/CSV](../../docs/history/wk-runs/wk-20261010T110731Z.md) records the source batch. [Previous core](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#core-and-status-before-completed-wk-110731-join) preserves the prior graph.

SCC reach bitsets agree with independent traversal of 31 actual image roots. No execution or semantic equivalence follows from these report checks.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| M2 saved graph/verdict join; no compiler change | 0 | Independent report traversal and WK count agreement; no new execution |
