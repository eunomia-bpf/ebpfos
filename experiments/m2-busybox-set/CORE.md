# Common core — 2026-10-07

**The shared locking/scheduling/printk/allocation cycle has a minimal known
dependency closure of1,925 nodes:1,821 image functions plus104 binding/helper
nodes. Every member is reached by13,672/21,462 image roots (63.70%).** This is a priority set, not an admitted set.

Canonical `/workspaces/canonical/20261006-2d3e88d9f/`, original LLVM18.1.3 IR;
use the existing structured graph with recorded typed binding alternatives and
11 lifted assembly definitions. No IR/BTF/image copy or new census pass.
Each root counts once (including itself), across cycles and repeated paths.
Unknown calls can enlarge these sets; possible target alternatives are retained.

| Core function / group | Known image closures reaching it | Original direct graph |
| --- | ---: | ---: |
| `native_sched_clock` | 13,971 (65.10%) | 11,342 |
| `sched_clock` | 13,949 | 11,283 |
| `strcmp` | 13,796 | 9,011 |
| `strlen` | 13,778 | 11,722 |
| `xas_start` / `xas_load` | 13,739 / 13,736 | 8,726 / 8,723 |
| `_raw_spin_unlock` / `_raw_spin_unlock_irqrestore` | 13,684 / 13,678 | 11,484 / 11,533 |
| `_raw_spin_lock` / `_raw_spin_lock_irqsave` | 13,672 each | 11,480 / 11,530 |
| `schedule` / `__schedule` | 13,672 each | 8,639 each |
| `_printk` / `vprintk_emit` | 13,672 each | 10,976 each |
| `__kmalloc_noprof` / `kmem_cache_alloc_noprof` | 13,672 each | 8,639 each |

The last four families lie in the same1,275-node strongly connected component:
no member can have a closed known dependency graph without the others.
Its transitive dependencies give the1,925-node core above; this is the minimal
set closed under the **recorded** edges containing that cycle. Exactly1,821
image functions have majority (>50%) reach, and these are the core's image
members. A single high-ranked leaf already reaches a majority; that does not
make one compiler fix sufficient to admit those callers.

**Open obligations:**469 core nodes have unresolved indirect sites,1,165 have
opaque assembly sites, and `copy_mc_enhanced_fast_string`/`__switch_to_asm`
have declaration-only bodies; these overlap.
The100 compiler binding nodes retain target-set obligations. Reach is static
and may overapproximate callbacks; missing targets/assembly can undercount.
It is neither BusyBox call frequency nor a count of newly admitted callers.
WK's individual stock verdicts and closure conjunction will determine gains.

Raw: `results/m2-core-20261007.tar.gz` contains `ranked-functions.tsv`
(all21,900 named nodes, sorted by reach), `majority-core.tsv`, `common-core.tsv`,
`summary.json` (cycle members), accounting checks and the report script.
The script reads graphs directly from `results/m2-linear-sha-round-20261007.tar.gz`;
that archive retains the original C++ census outputs and graph scope.
SCC bitset counts agree with independent traversal of31 real roots and controls
for cycles, duplicate paths, unavailable roots and outside targets.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Measurement only; no compiler change | 0 | None required; no execution claimed |
