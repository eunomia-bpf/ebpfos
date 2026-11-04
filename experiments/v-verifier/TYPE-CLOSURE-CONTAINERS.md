# Container-of through complete callers, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Two real `2d3e88d9f` BusyBox-cohort callbacks compile with their whole
source closures, pass the stock verifier, and run in four-vCPU KVM.
Separate native and eBPF guests match **2,048 cases and full-width serialized
post-states, zero differences**. No source function or callee is rewritten.

| Source root | Closure bodies | Enclosing object / member offset | Cases | Admitted | Running |
| --- | ---: | --- | ---: | ---: | ---: |
| `free_vmap_area_rb_augment_cb_rotate` | 1 | `vmap_area.rb_node`, 16 bytes | 1,024 | 1 | 1 |
| `__anon_vma_interval_tree_augment_rotate` | 1 | `anon_vma_chain.rb`, 32 bytes | 1,024 | 1 | 1 |

Both callbacks come from Linux's augmented-rbtree macros. The first copies
the old subtree size into the new node and recomputes the old node's maximum
from its interval and children. The second similarly updates an interval
endpoint aggregate, reading the old chain's VMA. All original direct callees
are already inlined in the canonical IR; these are actual singleton source
closures, not cuts with stubbed callees.

A compiled constructor creates the entire enclosing object. Its member
pointer is a borrow of that known region; direct BPF calls retain the
region, offset and lifetime in caller context. The source still computes
`container = member - offsetof(T, member)`. The original IR's **-16 and
-32 byte GEPs remain**. The stock verifier can follow them because they
stay inside the actual enclosing allocation supplied by the complete caller.
It also follows the child-node pointers stored in the caller's stack.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-container-source-closures-repeat`, [results/v-container-source-closures-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-container-source-closures-2d3e88d-20261007.tar.gz.md), [results/v-container-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-container-canonical-admission-2d3e88d-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-containers).
