# Common core — 2026-10-10

**WK's last completed (`001808`) preparation graph has a minimal lock-dependent set of 2,051
nodes: 1,928 image functions and 123 other nodes. Every member is reached by
14,345/21,462 image roots (66.84%).** This is a dependency priority, not admission.

Input: `results/wk-20261010T001808Z/functions.tsv.gz` (21,322 prepared bodies).
The reader also streams compressed WK batches without extraction.
Canonical LLVM 18.1.3 IR stays at `/workspaces/canonical/20261006-2d3e88d9f/`.
Saved image membership supplies 21,462 roots, including bodies absent from WK.
Each root counts once, including itself, through cycles and repeated paths.
No new census or IR/BTF/image copy. Admission is reported separately in STATUS.

| Function / group | Known image closures reaching it |
| --- | ---: |
| `native_sched_clock` | 14,348 (66.85%) |
| `sched_clock` | 14,345 |
| `strcmp` / `strlen` | 14,461 / 14,443 |
| `xas_start` / `xas_load` | 14,357 / 14,355 |
| `bpf_trace_run2` / `bpf_trace_run1` | 14,345 / 14,345 |
| `_raw_spin_unlock` / `_raw_spin_unlock_irqrestore` | 14,345 / 14,345 |
| `_raw_spin_lock` / `_raw_spin_lock_irqsave` | 14,345 each |
| `schedule` / `__schedule` | 14,345 each |
| `_printk` / `vprintk_emit` | 14,345 each |
| `__kmalloc_noprof` / `kmem_cache_alloc_noprof` | 14,345 each |

The last four families share a 1,501-function dependency cycle. Closing its
recorded dependencies requires the whole 2,051-node set. Its 1,928 image members
are exactly the image functions with majority (>50%) reach. A highly reached
leaf alone is insufficient to admit callers with other rejected dependencies.

**Open obligations:** 335 core bodies have unresolved indirect sites and 1,202
have recorded assembly sites (overlapping). Of the core nodes, 103 lack bodies
in WK's graph, including binding entries and `copy_mc_enhanced_fast_string` /
`__switch_to_asm`; no historical binding targets are injected. Assembly-site
presence is not a lowering failure. Missing targets can enlarge the closure.
These counts are neither BusyBox call frequency nor predicted admission gains.

[Raw ranking](../../results/m2-core-wk-001808-20261010.tar.gz): full `ranked-functions.tsv` (22,128
names), `majority-core.tsv`, `common-core.tsv`, summary and report script.
[Previous snapshot](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#core-and-status-before-completed-wk-001808-join).
SCC bitsets agree with independent traversal of 31 actual image roots.
The prior completed graph had 1,929 image core members. 349 functions change recorded edge sets; 1 image member leaves and 0 enter. Reach counts and the dependency cycle remain unchanged. This is not an admission gain.
Graph ranking does not establish admission or source equivalence.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Completed WK graph ranking; no compiler change | 0 | Report traversal checks; no execution claimed |

[Committed core CSV](CORE-001808.csv) contains all 2,051 members and their reach/obstruction counts.
