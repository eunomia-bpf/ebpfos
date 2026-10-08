# Common core — 2026-10-08

**WK's current preparation graph has a minimal lock-dependent set of 2,243
nodes: 2,127 image functions and 116 other nodes. Every member is reached by
13,676/21,462 image roots (63.72%).** This is a dependency priority, not admission.

Input: `results/wk-20261008T014152Z/functions.tsv.gz` (21,168 prepared bodies).
Canonical LLVM 18.1.3 IR stays at `/workspaces/canonical/20261006-2d3e88d9f/`.
Saved image membership supplies 21,462 roots, including bodies absent from WK.
Each root counts once, including itself, through cycles and repeated paths.
No new census or IR/BTF/image copy. Admission is reported separately in STATUS.

| Function / group | Known image closures reaching it |
| --- | ---: |
| `native_sched_clock` | 13,975 (65.12%) |
| `sched_clock` | 13,953 |
| `strcmp` / `strlen` | 13,800 / 13,782 |
| `xas_start` / `xas_load` | 13,743 / 13,740 |
| `bpf_trace_run2` / `bpf_trace_run1` | 13,736 / 13,735 |
| `_raw_spin_unlock` / `_raw_spin_unlock_irqrestore` | 13,688 / 13,682 |
| `_raw_spin_lock` / `_raw_spin_lock_irqsave` | 13,676 each |
| `schedule` / `__schedule` | 13,676 each |
| `_printk` / `vprintk_emit` | 13,676 each |
| `__kmalloc_noprof` / `kmem_cache_alloc_noprof` | 13,676 each |

The last four families share a 1,180-function dependency cycle. Closing its
recorded dependencies requires the whole 2,243-node set. Its 2,127 image members
are exactly the image functions with majority (>50%) reach. A highly reached
leaf alone is insufficient to admit callers with other rejected dependencies.

**Open obligations:** 546 core bodies have unresolved indirect sites and 1,187
have recorded assembly sites (overlapping). Of the core nodes, 103 lack bodies
in WK's graph, including binding entries and `copy_mc_enhanced_fast_string` /
`__switch_to_asm`; no historical binding targets are injected. Assembly-site
presence is not a lowering failure. Missing targets can enlarge the closure.
These counts are neither BusyBox call frequency nor predicted admission gains.

Raw: `results/m2-core-wk-014152-20261008.tar.gz`: full `ranked-functions.tsv` (21,984
names), `majority-core.tsv`, `common-core.tsv`, summary and report script.
SCC bitsets agree with independent traversal of 31 actual image roots.
The previous WK ranking remains in `results/m2-core-current-wk-20261008.tar.gz`;
graph changes do not establish compiler progress.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Current WK graph ranking; no compiler change | 0 | Report traversal checks; no execution claimed |
