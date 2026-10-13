# Memory required across branches

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Require the same bounded object on every returning path | Pending WK; four further contracts: `__mutex_remove_waiter`, `insert_vmap_area`, `post_alloc_hook`, `collect_event` | 2,048 separate-native KVM pairs, zero differences; baseline, nullable and short-map callers reject |

Shared U rule; 141 controls pass, original instructions unchanged. Eight globals
verify at 575 instructions; limits unchanged. No kernel change, new KOperation,
original load loop or full run. [CSV](PATH-REQUIRED-MEMORY-20261013.csv) cites
`results/v-path-required-memory-20261013/raw.tar.gz`, including earlier controls
that did not exercise the rule. LLVM 18.1.3; L1 `11d33b167c3e`, native `b068d04e3e74`.
