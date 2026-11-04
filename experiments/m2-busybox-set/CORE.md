# Common core: frozen membership, current verdicts

WK `132432` supplies the frozen lock-dependent set: **2,051 nodes, including 1,928 image functions and 123 other nodes**. Every member is reached by 14,345/21,462 historical image roots (66.84%). This ranks source dependencies and does not predict admission. [Membership/reach CSV](CORE-132432.csv); historical raw `results/wk-20261010T132432Z/functions.tsv.gz`. Each root counts once through cycles and repeated paths.

| Function / group | Historical image closures reaching it |
| --- | ---: |
| `native_sched_clock` / `sched_clock` | 14,348 / 14,345 |
| `strcmp` / `strlen` | 14,461 / 14,443 |
| `xas_start` / `xas_load` | 14,357 / 14,355 |
| `bpf_trace_run2` / `bpf_trace_run1` | 14,345 / 14,345 |
| `_raw_spin_unlock` / `_raw_spin_unlock_irqrestore` | 14,345 / 14,345 |
| `_raw_spin_lock` / `schedule` | 14,345 / 14,345 |
| `_printk` / `vprintk_emit` | 14,345 / 14,345 |
| `__kmalloc_noprof` / `kmem_cache_alloc_noprof` | 14,345 / 14,345 |

The lock, schedule, printing and allocation families share a 1,501-function dependency cycle. Closing the recorded dependencies requires the entire set; missing targets can enlarge it. Closing highly reached leaves does not admit callers with other rejected dependencies.

Historical obligations remain: 335 core bodies have unresolved indirect sites and 1,202 have assembly sites (overlapping); 103 nodes lack recorded bodies, including bindings and `copy_mc_enhanced_fast_string` / `__switch_to_asm`. These are frozen source observations, not current compiler failure counts. No historical target is injected.

Completed L1 WK `222602` joins **1,926 measured members: 795 compiled, 73 admitted, 59 closure-complete**. [Verdict CSV](CORE-222602-verdicts.csv) retains original/auxiliary scope, absent rows and current full-graph closure flags. Previous L1 `201109`: 796 compiled, 73 admitted, 59 closed. The single CORE compilation loss is named in the [changes CSV](STATUS-222602-changes.csv); all eleven new admissions and nine new closures lie outside CORE.

Both L1 cohorts use image `2c01257669ea` / descriptor BTF `e13e42b7c001`, with unchanged limits. Historical stock `162136` records 782 compiled / 73 admitted / 59 closed on image `b068d04e3e74`; it is not a matched compiler/image arm. Frozen membership is never reranked as graphs or verifier inputs change. [STATUS](STATUS.md) and [current counts](STATUS-222602-counts.csv) retain the cohort distinction; [WK analysis/CSV](../../archive/history/wk-runs/wk-20261010T222602Z.md) supplies the completed result.

[Previous CORE/STATUS](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#core-and-status-before-completed-wk-222602-join) preserve older graph, prior-plugin, stock-selected and driver-repair claims. The original SCC bitsets agreed with independent traversal of 31 image roots; this was report validation, not execution or semantic equivalence.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| M2 saved graph/verdict join; no compiler change | 0 | Saved WK count agreement; no new execution |

Switching stays frozen. Canonical IR/BTF/images were never copied. All-eBPF boot/BusyBox remains untested.
